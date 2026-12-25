#!/usr/bin/env python3
"""Checks gabtoml against Python's tomllib.

Usage: toml_check.py [FOLDER WITH THE TOOLS] [--seed N] [--rounds N]

Random documents, right and broken: the JSON must hold the same values, and both must agree on what is valid. Edits:
tomllib must read the changed value from the result, and lines that the edit doesn't concern must be the same bytes.
From Python 3.15 on tomllib reads TOML 1.1, so there gabtoml is asked for 1.1 as well. What differs on purpose is
listed in `known`.
"""
import copy, datetime, json, math, os, random, re, stat, subprocess, sys, tempfile, tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def option(name, usual):
    if name not in args: return usual
    i = args.index(name); value = int(args[i + 1]); del args[i:i + 2]
    return value
SEED = option("--seed", 1)
ROUNDS = option("--rounds", 1500)
TOOL = os.path.join(os.path.abspath(args[0] if args else os.path.join(HERE, "..", "bin")), "gabtoml")
rng = random.Random(SEED)
count, wrong = {}, []
try: tomllib.loads("a = {b = 1,}"); NEW = ["--toml", "1.1"]
except tomllib.TOMLDecodeError: NEW = []

def check(group, what, ours, theirs):
    count[group] = count.get(group, 0) + 1
    if ours == theirs: return True
    wrong.append(what)
    if len(wrong) <= 12: print("DIFFERENT %s: %s\n   expected %.600r\n   got      %.600r" % (group, what, theirs, ours))
    return False

def run(*words, data=b"", version=NEW):
    if isinstance(data, str): data = data.encode()
    p = subprocess.run([TOOL, *version, *words], input=data, capture_output=True)
    if p.returncode and p.stdout: check("refusals", "output before an error: %r" % (words,), p.stdout, b"")
    return p.stdout, p.returncode, p.stderr.decode("utf-8", "replace")

# Values as both can show them. A number keeps whether it is whole.

def plain(v):
    """What tomllib read, in the way gabtoml writes it."""
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    if isinstance(v, list): return [plain(x) for x in v]
    if isinstance(v, float):
        if math.isnan(v): return "nan"
        if math.isinf(v): return "inf" if v > 0 else "-inf"
        return ("f", repr(v))
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)): return ("t", type(v).__name__, str(v))
    return v

def read_json(text):
    def number(s):
        x = float(s)
        return ("inf" if x > 0 else "-inf") if math.isinf(x) else ("f", repr(x))
    return json.loads(text, parse_float=number)

DATED = re.compile(r"\d{4}-\d\d-\d\d([Tt ]\d\d:\d\d(:\d\d(\.\d+)?)?([Zz]|[+-]\d\d:\d\d)?)?|\d\d:\d\d(:\d\d(\.\d+)?)?")
def same(ours, theirs):
    """A date is text in JSON. It is right if tomllib reads that text as the same date."""
    if type(theirs) is tuple and theirs[0] == "t": return isinstance(ours, str) and DATED.fullmatch(ours) is not None and plain(tomllib.loads("a = " + ours)["a"]) == theirs
    if type(ours) is not type(theirs): return False
    if isinstance(theirs, dict): return list(ours) == list(theirs) and all(same(ours[k], theirs[k]) for k in theirs)
    if isinstance(theirs, list): return len(ours) == len(theirs) and all(map(same, ours, theirs))
    return ours == theirs

def too_wide(v):
    if isinstance(v, dict): return any(map(too_wide, v.values()))
    if isinstance(v, list): return any(map(too_wide, v))
    return isinstance(v, int) and not -2**63 <= v < 2**63

def judge(data):
    """The value, or None if the text is no TOML."""
    if isinstance(data, bytes):
        try: data = data.decode()
        except UnicodeDecodeError: return None
    try: v = tomllib.loads(data)
    except (tomllib.TOMLDecodeError, ValueError): return None
    # gabtoml refuses integers beyond 64 bits. The specification lets it, tomllib takes them.
    return None if too_wide(v) else v

def compare(group, data, what):
    theirs = judge(data)
    out, status, err = run(data=data)
    if theirs is None:
        check(group + ", broken", what, status, 2)
        check(group + ", broken", what + ": the place is named", bool(re.match(r"gabtoml: standard input:\d+:\d+: .", err)), True)
    elif check(group + ", valid", what + " is accepted: " + err, status, 0):
        ours = read_json(out)
        check(group + ", valid", what, True if same(ours, plain(theirs)) else ours, True if same(ours, plain(theirs)) else plain(theirs))
        check(group + ", valid", what + ": one line", out.count(b"\n"), 1)
    check(group + (", broken" if theirs is None else ", valid"), what + " --check", run("--check", data=data)[:2], (b"", 0 if theirs is not None else 2))
    return theirs

# Random documents

BARE = ["a", "b", "c", "d", "x", "name", "1", "0", "a-b", "_"]
ODD = ['"a"', "'b'", '"x y"', "'a.b'", '""', '"\\u0061"', '"é"', '"q\\"q"', "'\\'", '"\\t"', '"#"', '"="']
def key(): return rng.choice(BARE) if rng.random() < 0.85 else rng.choice(ODD)
def gap(): return rng.choice(["", "", "", " ", "\t", "  "])
def dotted(most=3): return (gap() + "." + gap()).join(key() for _ in range(rng.choice([1, 1, 1, 1, 2, most])))
notes = 0
def note():
    global notes
    notes += 1
    return "# note %d%s" % (notes, rng.choice(["", " \"", " '''", " ] }", " é\t", " [a]"]))

SCALARS = ["1", "0", "-0", "+7", "-12", "1_000", "0xff", "0xDead_beef", "0o17", "0b1_01", "9223372036854775807", "-9223372036854775808", "1.5", "-0.0", "+1.0", "1e3", "1E-07", "1.5e-7", "100e-5", "1.5E-3", "1_0e-5", "6.02_2e+23", "3.14159265358979", "1e400", "inf", "-inf", "+inf", "nan", "-nan", "true", "false",
    '""', "''", '"plain text"', "'raw \\ text'", "'say \"hi\"'", '"it\'s"', '"a\\tb\\n\\"q\\" \\\\ \\b\\f\\r"', '"\\u00e9\\U0001F600\\u0000\\u007f"', '"tab\there"', "'tab\there'", '"é ü 漢字 😀"', '"[x] # no comment"', '"a long text that is wider than one look at 32 bytes, and then \\"some\\" more"',
    '""""""', "''''''", '"""\nfirst\nsecond"""', '"""a\\\n   b\\  \n\n  c"""', '"""two "" quotes"""', '"""end""""', '"""end"""""', "'''\nraw \\ text\n[x]\n'''", "'''it''s'''", "'''end'''''", '"""\n[a]\nb = 1\n"""', '"""\r\nx\r\ny"""',
    "1979-05-27", "1979-05-27T07:32:00Z", "1979-05-27t07:32:00z", "1979-05-27 07:32:00.999999", "1979-05-27T00:32:00-07:00", "2000-02-29", "07:32:00", "23:59:59.5"]
def scalar():
    r = rng.random()
    if r < 0.7: return rng.choice(SCALARS)
    if r < 0.85: return str(rng.randrange(-10**rng.randrange(1, 18), 10**rng.randrange(1, 18)))
    return repr(rng.uniform(-1, 1) * 10.0**rng.randrange(-30, 30))
def fill(): return rng.choice(["", " ", " ", "\n", "\n\n  ", " %s\n  " % note()]) if rng.random() < 0.5 else ""
def value(deep=0):
    r = rng.random()
    if deep > 3 or r < 0.7: return scalar()
    if r < 0.87:
        items = [fill() + value(deep + 1) + fill() for _ in range(rng.randrange(4))]
        return "[" + ",".join(items) + ("," + fill() if items and rng.random() < 0.3 else "" if items else fill()) + "]"
    return "{" + ",".join(gap() + dotted(2) + gap() + "=" + gap() + value(deep + 1) + gap() for _ in range(rng.randrange(4))) + "}"
def statement(): return gap() + dotted() + gap() + "=" + gap() + value() + gap() + (note() if rng.random() < 0.2 else "")
def header(names):
    if names and rng.random() < 0.6: path = rng.choice(names) + ("." + key() if rng.random() < 0.5 else "")
    else: path = dotted()
    names.append(path)
    a, b = ("[[", "]]") if rng.random() < 0.35 else ("[", "]")
    return gap() + a + gap() + path + gap() + b + gap() + (note() if rng.random() < 0.2 else "")
def document(lines, end="\n"):
    out, names = [], []
    for _ in range(lines):
        r = rng.random()
        out.append(statement() if r < 0.55 else header(names) if r < 0.8 else "" if r < 0.9 else note())
    return end.join(out) + (end if rng.random() < 0.8 else "")

def likely(lines):
    """A document that is probably valid: statements that tomllib doesn't take are left out."""
    kept, names = [], []
    for _ in range(lines):
        r = rng.random()
        more = statement() if r < 0.6 else header(names) if r < 0.85 else "" if r < 0.92 else note()
        if judge("\n".join(kept + [more])) is not None: kept.append(more)
    return "\n".join(kept) + "\n"

def broken(text):
    b = bytearray(text.encode())
    for _ in range(rng.choice([1, 1, 2])):
        if not b: break
        i = rng.randrange(len(b))
        r = rng.random()
        if r < 0.4: del b[i]
        elif r < 0.7: b.insert(i, rng.choice(b"\"'[]{}=.,#\\\n\r\t _-+0eTZx:\x00\x7f\xff\xc3"))
        elif r < 0.85: b[i] = rng.randrange(256)
        else: del b[i:i + rng.randrange(1, 12)]
    return bytes(b)

# What is right or wrong by the specification, whatever Python's version

RIGHT = ["", "\n", "# only a note", "a=1", "a.b.c=1\na.b.d=2", "[a]\n[a.b]\n", "[a.b]\n[a]\n", "[a.b.c]\n[a]\nb.d=1", "[[a]]\n[a.b]\n[[a]]\n[a.b]", "[a]\nb.c=1\n[a.b.d]\n", "3.14=1", "a=1\r\nb=2\r\n", "\"\"=1", "a={}", "a=[[],[{}]]", "a=[1,2,]", "a = [\n# x\n]", "a=0001-01-01", "a=1.0e+05", "a='''\n'''", "[ a . \"b\" ]", "a=[1,'x',2.0]", "a = { b.c = 1, b.d = 2 }"]
WRONG = ["a", "a=", "=1", "a=1 b=2", "a=1\na=2", "a=1\n\"a\"=2", "a=1\n[a]", "[a]\n[a]", "[a]\nb=1\n[a.b]", "a.b=1\n[a]", "a.b=1\na=2", "a=2\na.b=1", "[a]\nb.c=1\n[a.b]", "[a.b]\n[a]\nb.c=1", "[[a]]\n[a]", "[a]\n[[a]]", "a=[]\n[[a]]", "a=[{}]\n[a.b]", "[[a.b]]\n[a]\nb.c=1", "a={}\n[a.b]", "a={}\na.b=1", "a={b=1,b=2}", "a={b.c=1,b=2}", "a={b={},b.c=1}", "a={b=1", "a=[1", "a=[1 2]", "a=[,]", "a={,}",
    "a=01", "a=-01", "a=1_", "a=_1", "a=1__0", "a=0x", "a=0xg", "a=+0x1", "a=0X1", "a=0b2", "a=1.", "a=.1", "a=1.e1", "a=1e", "a=1._0", "a=1_.0", "a=1e_1", "a=00.1", "a=Inf", "a=+true", "a=True", "a=nul", "a=1-2", "a=9223372036854775808", "a=-9223372036854775809", "a=0x8000000000000000",
    "a=2001-02-29", "a=2000-13-01", "a=2000-00-01", "a=2000-01-32", "a=1-1-1", "a=24:00:00", "a=10:60:00", "a=10:00:61", "a=10:00:00.", "a=10:00:00Z", "a=2000-01-01T", "a=2000-01-01T10", "a=2000-01-01T10:00:00+1:00", "a=2000-01-01T10:00:00+24:00", "a=2000-01-01  10:00:00", "a=2000-01-01Z",
    "a=\"x", "a='x", "a=\"x\ny\"", "a='x\ny'", "a=\"\"\"x", "a='''x''", "a=\"\\z\"", "a=\"\\u12\"", "a=\"\\ud800\"", "a=\"\\U00110000\"", "a=\"\x01\"", "a='\x7f'", "a=\"\"\"\x02\"\"\"", "a=\"\"\"x\\ y\"\"\"", "a='''x''''''", "a=\"\"\"\"\"\"\"\"\"", "a=1 # \x00", "# \x7f", "a=1\rb=2", "# x\r", "a=\"x\ry\"",
    "[a", "[]", "[a]]", "[[a]", "[a.]", "[.a]", "[a..b]", "[a] b=1", "[ [a]]", "[[a] ]", "a..b=1", ".a=1", "a.=1", "é=1", "a b=1", "\"\"\"a\"\"\"=1", "\"a\nb\"=1", "[a\n]", "a\n=1", "a=\n1", b"a='\xff'", b"a='\xc0\x80'", b"# \xed\xa0\x80", "\u00a0a=1"]
ONLY_NEW = [("a={b=1,}", {"a": {"b": 1}}), ("a={\nb=1 # x\n,\n# y\nc=2\n}", {"a": {"b": 1, "c": 2}}), ("a={\n}", {"a": {}}), ('a="\\e[\\x41"', {"a": "\x1b[A"}), ("a=07:32", {"a": "07:32"}), ("a=2000-01-01 07:32Z", {"a": "2000-01-01 07:32Z"})]
# Where gabtoml goes by the specification and tomllib can't: Python has no year 0 and no second 60.
known = [("a=0000-01-01", {"a": "0000-01-01"}), ("a=23:59:60", {"a": "23:59:60"}), ("\ufeffa=1", {"a": 1})]

def check_reading():
    for text in RIGHT:
        out, status, err = run(data=text, version=[])
        check("rules", "%r is right: %s" % (text, err), status, 0)
        if status == 0: check("rules", repr(text), same(read_json(out), plain(tomllib.loads(text))), True)
    for text in WRONG:
        for version in ([], ["--toml", "1.1"]): check("rules", "%r is wrong" % text, run(data=text, version=version)[1], 2)
        # The same far into a large text, where several processors read.
        if isinstance(text, str) and not text.endswith("\r") and rng.random() < 0.5:
            big = "".join("[t%d]\nv = %d\n" % (i, i) for i in range(30000))
            check("rules", "%r is wrong behind much else" % text, run(data=big + "[zz]\n[[zz.yy]]\n" + text.replace("[a", "[zz.yy.a") + "\n" + "[u]\n" * 1)[1], 2)
    for text, value in ONLY_NEW:
        check("rules", "%r is wrong in 1.0" % text, run(data=text, version=[])[1], 2)
        out, status, err = run(data=text, version=["--toml", "1.1"])
        check("rules", "%r in 1.1: %s" % (text, err), json.loads(out or "0"), value)
    for text, value in known: check("rules", repr(text), json.loads(run(data=text)[0] or "0"), value)
    # Depth: 500 levels are read, more are refused, alone and far into a large text that several processors read.
    front = "".join("[t%d]\nv = %d\n" % (i, i) for i in range(30000))
    path = lambda n: ".".join(["k"] * n)
    chain = "".join("[[%s]]\n" % path(n) for n in range(1, 501))
    for text, fine in [("[z]\na = " + "[" * 500 + "]" * 500, True), ("[z]\na = " + "[" * 501 + "]" * 501, False), ("[z]\na = " + "{b = " * 500 + "1" + "}" * 500, True), ("[z]\na = " + "[" * 100000, False),
            ("[%s]\n%s = 1\n" % (path(500), path(500)), True), ("[%s]" % path(501), False), ("[z]\n%s = 1" % path(501), False), (chain + path(500) + " = {%s = 1}" % path(500), True)]:
        for data in (text, front + text):
            out, status, err = run(data=data)
            check("rules", "%.60r with depth: %s" % (text, err[:200]), status, 0 if fine else 2)
            if fine:
                check("rules", "%.60r with depth is whole" % text, (out.count(b"["), out.count(b"{")), (out.count(b"]"), out.count(b"}")))
                check("rules", "fmt of %.60r" % text, run("fmt", data=data)[1], 0)
                check("rules", "--del in %.60r" % text, run("--del", "z" if text[1] == "z" else "k", data=data)[1], 0)
    for text, place in [("a=1\nb = @", "2:5"), ("'é' = 'é' x", "1:11"), ("a=1\n\n[b]\na=1\na=2", "5:1"), ("a='x", "1:3"), ("[a]\nx=1\n[a]", "3:2"), ("a=1\r\nb=2 2", "2:5")]:
        check("rules", "the place in %r" % text, run("--check", data=text)[2].split(": ")[1].split(":", 1)[1:], [place])
    for k in range(ROUNDS):
        text = document(rng.randrange(1, 9)) if k % 3 else likely(rng.randrange(3, 25))
        if k % 7 == 0: text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        compare("random", text, repr(text))
        text = broken(text)
        compare("random", text, repr(text))

def large(lines, kind):
    out, names = [], []
    for i in range(lines):
        if kind == "tables": out += ["[t%d]" % i, "id = %d" % i, "name = \"table %d\"" % i, "x.y = [%d, 2, {a = 1}]" % i] + (["[t%d.sub.deep]" % i, "k = '''\n[t%d]\n'''" % i] if i % 5 == 0 else [])
        elif kind == "list": out += ["[[package]]", "name = \"p%d\"" % i, "version = \"1.%d.0\"" % i, "dependencies = [", " \"p%d\"," % (i + 1), "]"] + (["[package.extra]", "z = %d" % i] if i % 97 == 0 else []) + ([""] if i % 3 else [])
        elif kind == "flat": out.append("key_%d = %s" % (i, rng.choice(SCALARS)))
        elif kind == "servers": out += ["[servers.s%d]" % i, "ip = \"10.0.0.%d\"" % (i % 256), "", "[[servers.s%d.disk]]" % i, "[[servers.s%d.disk]]" % i, "size = %d" % i]
        elif kind == "hidden": out += ["k%d = [" % i, "[1, 2]", ",", "[%d]" % i, "]", "s%d = '''" % i, "[t]", "a = 1", "'''"]
    return "\n".join(out) + "\n"

def check_large():
    for kind, lines in [("tables", 14000), ("list", 16000), ("flat", 40000), ("servers", 9000), ("hidden", 12000)]:
        text = large(lines, kind)
        value = compare("large", text, "a large document of " + kind)
        for end, what in [("[zz]\n[zz]\n", "a table twice at the end"), ("a = \n", "a missing value at the end")]: compare("large", text + end, kind + ", " + what)
        at = text.index("\n", len(text) // 2)
        compare("large", text[:at] + "\n\"\"\" = 1\n" + text[at:], kind + ", broken in the middle")
        first = {"tables": "[t0]\n", "list": "[package]\n", "flat": "key_7 = 1\n", "servers": "[servers.s5]\n", "hidden": "k9 = 1\n"}[kind]
        compare("large", text + first, kind + ", what the start has again")
        spot = rng.randrange(lines - 5)
        for path in {"tables": [["t%d" % spot, "x", "y", 2, "a"], ["t%d" % spot]], "list": [["package", spot, "name"], ["package", spot], ["package", lines - 1, "dependencies", 0]], "flat": [["key_%d" % spot]], "servers": [["servers", "s%d" % spot, "disk", 1, "size"]], "hidden": [["k%d" % spot, 1, 0]]}[kind]:
            check_get(text, value, path)
            if kind != "tables" or len(path) > 1: edit(text, value, path, "set", quick=True)
            edit(text, value, path, "del", quick=True)
        check_format(text, value, kind)

# Paths and edits

def word(k):
    if isinstance(k, int): return str(k)
    if re.fullmatch(r"[A-Za-z0-9_-]+", k): return k
    if "'" not in k and k.isprintable() and rng.random() < 0.5: return "'" + k + "'"
    return json.dumps(k, ensure_ascii=rng.random() < 0.5).replace("\x7f", "\\u007f")
def path_text(path): return ".".join(map(word, path))

def places(v, path=()):
    if path: yield list(path)
    for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else []): yield from places(x, path + (k,))
def at(v, path):
    for k in path: v = v[k]
    return v

def check_get(text, value, path):
    out, status, err = run("--get", path_text(path), data=text)
    if check("get", "%s is there: %s" % (path, err), status, 0):
        check("get", "%s of %.300r" % (path, text), same(read_json(out), plain(at(value, path))), True)

def lost(old, new):
    """How many lines of `old` aren't in `new`, in order."""
    i, gone = 0, 0
    for line in old:
        try: i = new.index(line, i) + 1
        except ValueError: gone += 1
    return gone

def pruned(v, path):
    """Tables on the way that hold nothing any more go too: only what was deleted made them exist."""
    for n in range(len(path) - 1, 0, -1):
        if at(v, path[:n]) in ({}, []): del at(v, path[:n - 1])[path[n - 1]]
        yield copy.deepcopy(v)

def real(v, path):
    """In a table, a number is a key like any other."""
    out = []
    for k in path:
        out.append(k if isinstance(v, list) else str(k))
        try: v = v[out[-1]]
        except (KeyError, IndexError, TypeError): v = None
    return out

def same_start(a, b):
    low, high = 0, min(len(a), len(b))
    while low < high:
        n = (low + high + 1) // 2
        if a[:n] == b[:n]: low = n
        else: high = n - 1
    return low

refused = {}
def edit(text, value, path, how, quick=False):
    path = real(value, path)
    want = copy.deepcopy(value)
    exists, parent = True, None
    try:
        parent = at(want, path[:-1]); parent[path[-1]]
        exists = not isinstance(parent, str)
    except (KeyError, IndexError, TypeError): exists = False
    if how == "del":
        words = ["--del", path_text(path)]
        if not exists:
            check("edit", "deleting %s, which isn't there" % path, run(*words, data=text)[1], 1)
            return
        del parent[path[-1]]
    else:
        if how == "text":
            new = rng.choice(["", "plain", 'q"\\\n\t\x01', "é=1", "a = b"])
            words = ["--set-str", path_text(path) + "=" + new]
        else:
            raw = rng.choice(["5", '"new"', "[1, 2]", "{a = 1}", "1979-05-27", "'''x\ny'''", "2.5"])
            new = tomllib.loads("a = " + raw)["a"]
            words = ["--set", path_text(path) + "=" + raw]
        spot = want
        try:
            for k in path[:-1]:
                if isinstance(spot, dict): spot = spot.setdefault(str(k), {})
                else: spot = spot[k]
            if isinstance(spot, list) and path[-1] == len(spot): spot.append(new)
            else: spot[path[-1] if isinstance(spot, list) else str(path[-1])] = new
        except (KeyError, IndexError, TypeError): want = None
    out, status, err = run(*words, data=text)
    what = "%s of %.2000r" % (words, text)
    if status:
        # A table that has headers can't become a value, a list of tables gets no values, and no path goes through a value.
        why = err.split(": ")[-1].strip()
        fine = status == 2 and (want is None or how != "del" and ("is a table" in err or "is an array of tables" in err or bool(re.search(r"the list has \d+ tables", err))))
        check("edit", what + " is refused: " + why, fine, True)
        refused[re.sub(r"^\S+ ", "", why)] = refused.get(re.sub(r"^\S+ ", "", why), 0) + 1
        return
    new_text = out.decode()
    got = judge(new_text)
    wanted = [want]
    if how == "del" and want is not None: wanted += list(pruned(copy.deepcopy(want), path))
    ok = got is not None and any(alike(got, w) for w in wanted)
    check("edit", what + " gives " + ("a large text" if quick else repr(new_text)), ok, True)
    if quick:
        a, b = same_start(text, new_text), same_start(text[::-1], new_text[::-1])
        check("edit", what + ": one place changes", len(text) - a - b < 400, True)
        return
    old, new = text.split("\n"), new_text.split("\n")
    if how != "del":
        inside = exists and (isinstance(at(value, path), (list, dict, str)))
        if not inside: check("edit", what + ": other lines stay, " + repr(new_text), lost(old, new) <= 1, True)
    else: check("edit", what + ": no new lines, " + repr(new_text), lost(new, old) <= 2 or same_start(text, new_text) + same_start(text[::-1], new_text[::-1]) >= len(new_text), True)

def alike(a, b): return json.dumps(plain(a), sort_keys=True) == json.dumps(plain(b), sort_keys=True)

def check_edits():
    for k in range(ROUNDS // 2):
        text = likely(rng.randrange(1, 14))
        if k % 5 == 0: text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        if k % 4 == 0: text = text.rstrip("\r\n")
        value = judge(text)
        if value is None: continue
        paths = list(places(value))
        for path in rng.sample(paths, min(4, len(paths))):
            check_get(text, value, path)
            edit(text, value, path, rng.choice(["set", "text"]))
            edit(text, value, path, "del")
            other = path[:rng.randrange(len(path) + 1)] + rng.choice([["new"], ["new", "x y"], ["new", "b", "c"], [0], [len(at(value, path)) if isinstance(at(value, path), list) else 1]])
            edit(text, value, other, "set")
            edit(text, value, other, "del")
            try: at(value, real(value, other)); there = True
            except (KeyError, IndexError, TypeError): there = False
            if not there: check("get", "%s isn't there" % other, run("--get", path_text(other), data=text)[:2], (b"", 1))
        edit(text, value, rng.choice([["new"], ["new", "x y"], ["new", "b", "c"]]), "set")
        check_format(text, value, repr(text))
    out = run("--set", "a.b=2", "--del", "c", "--set-str", "a.d=x=y", data="c = 1\n[a]\nb = 1 # one\n")[0]
    check("edit", "several edits", out, b"[a]\nb = 2 # one\nd = \"x=y\"\n")
    for words in (["--set", "a"], ["--set", "a=1 2"], ["--set", "a=1\nb=2"], ["--set", "a="], ["--set", "a..b=1"], ["--set", "=1"], ["--get", ""], ["--get", "a", "--del", "a"], ["--nothing"], ["--check", "--get", "a"], ["-i"], ["--toml", "2"], ["x", "y"], ["-i", "--del", "a"]):
        check("refusals", "%s is refused" % words, run(*words, data="a = 1\n")[:2], (b"", 2))
    with tempfile.TemporaryDirectory() as folder:
        file, link = os.path.join(folder, "x.toml"), os.path.join(folder, "link")
        def fill(text):
            with open(file, "w") as f: f.write(text)
        fill("a = 1 # x\n"); os.chmod(file, 0o640); os.symlink("x.toml", link)
        check("edit", "-i", run("-i", "--set", "a=2", link)[:2], (b"", 0))
        check("edit", "-i writes the file", open(file).read(), "a = 2 # x\n")
        check("edit", "-i keeps permissions, links and leaves nothing behind", (stat.S_IMODE(os.stat(file).st_mode), os.path.islink(link), sorted(os.listdir(folder))), (0o640, True, ["link", "x.toml"]))
        fill("a = 1\na = 2\n")
        check("edit", "-i of a broken file", (run("-i", "--set", "a=2", file)[1], open(file).read()), (2, "a = 1\na = 2\n"))
        fill("a=1"); run("fmt", "-i", file)
        check("format", "fmt -i", open(file).read(), "a = 1\n")
        check("refusals", "a missing file", run(os.path.join(folder, "none"))[:2], (b"", 2))

def check_format(text, value, what):
    out, status, err = run("fmt", data=text)
    if not check("format", what + ": " + err, status, 0): return
    got = judge(out)
    check("format", what + " gives " + repr(out[:2000]), got is not None and alike(got, value) and same(json.loads(json.dumps(plain(got))), json.loads(json.dumps(plain(value)))), True)
    check("format", what + " twice", run("fmt", data=out)[0] == out, True)
    check("format", what + " --check", (run("fmt", "--check", data=out)[1], run("fmt", "--check", data=text)[1]), (0, 0 if out == text.encode() else 1))
    # All notes are kept. Those in texts look the same.
    check("format", what + " keeps notes", re.findall(rb"# note \d+", out), re.findall(rb"# note \d+", text.encode()))

check_reading()
check_large()
check_edits()
print("seed %d, Python %s, TOML %s" % (SEED, sys.version.split()[0], "1.1" if NEW else "1.0"))
print("edits refused: " + ", ".join("%d %s" % (n, k) for k, n in sorted(refused.items(), key=lambda x: -x[1])[:8]))
print("%d checks (%s), %d different" % (sum(count.values()), ", ".join("%s %d" % x for x in sorted(count.items())), len(wrong)))
sys.exit(1 if wrong else 0)
