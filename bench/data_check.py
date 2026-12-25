#!/usr/bin/env python3
"""Checks gabcsv, loc, pick and race against another way to get the same answer.

Usage: data_check.py [FOLDER WITH THE TOOLS] [--seed N] [TOOL]...

gabcsv: against Python's csv module. loc: against a plain count of lines below, on files made up here and on this
repository. pick: against `fzf --filter`, and against its own stated rules. race: against what the commands really do.
"""
import csv, io, json, math, os, random, re, shutil, statistics, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
SEED = 1
if "--seed" in args:
    i = args.index("--seed"); SEED = int(args[i + 1]); del args[i:i + 2]
TOOLS = ["gabcsv", "loc", "pick", "race"]
BIN = args[0] if args and args[0] not in TOOLS else os.path.join(HERE, "..", "bin")
WANTED = [a for a in args if a in TOOLS] or TOOLS
BIN = os.path.abspath(BIN)
rng = random.Random(SEED)
count = {}
wrong = []

def check(tool, what, ours, theirs):
    count[tool] = count.get(tool, 0) + 1
    if ours == theirs: return True
    wrong.append(what)
    if len(wrong) <= 15: print("DIFFERENT %s: %s\n   expected %r\n   got      %r" % (tool, what, str(theirs)[:400], str(ours)[:400]))
    return False

def run(tool, *words, data=b"", cwd=None):
    p = subprocess.run([os.path.join(BIN, tool), *words], input=data, capture_output=True, cwd=cwd)
    return p.stdout, p.returncode, p.stderr.decode("utf-8", "replace")

# gabcsv

FIELDS = ["", "a", "b", "abc", "x,y", 'say "hi"', "two\nlines", "tab\tin", "é", "1", "2", "10", "-3", "1.5", "0.1", "1e3", " 7", "007", "end\r\nx", '"', ",", "zeta", "Alpha", "null", "true", "12345678901234567890"]

def write(rows, sep=",", end="\n", quoting=csv.QUOTE_MINIMAL):
    out = io.StringIO()
    csv.writer(out, delimiter=sep, lineterminator=end, quoting=quoting).writerows(rows)
    return out.getvalue().encode()

def read(data, sep=","):
    return [r for r in csv.reader(io.StringIO(data.decode(), newline=""), delimiter=sep) if r]

def number(s):
    if not re.fullmatch(r"-?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", s): return None
    return float(s)

def one_table(rows, how):
    sep, end, quoting = how
    data = write(rows, sep, end, quoting)
    if rng.random() < 0.3: data = data[:-len(end)]
    if rng.random() < 0.2: data = b"\xef\xbb\xbf" + data
    flags = {",": [], "\t": ["-t"], ";": ["-d", ";"]}[sep]
    head, body = rows[0], rows[1:]
    name = "%d rows, %r, %r" % (len(body), sep, end)
    def table(*words):
        out, status, err = run("gabcsv", *flags, *words, data=data)
        return read(out, sep) if status == 0 else (status, err)
    check("gabcsv", "count, " + name, run("gabcsv", *flags, "count", data=data)[0], b"%d\n" % len(body))
    columns = [rng.randrange(len(head)) for _ in range(rng.randrange(1, 4))]
    names = write([[head[c] if rng.random() < 0.6 else str(c + 1) for c in columns]]).decode().strip("\n")
    check("gabcsv", "select %s, %s" % (names, name), table("select", names), [[r[c] for c in columns] for r in rows])
    c = rng.randrange(len(head))
    want = rng.choice(FIELDS)
    for op, test in [("==", lambda v: v == want), ("!=", lambda v: v != want), ("contains", lambda v: want in v)]:
        check("gabcsv", "filter %s %r, %s" % (op, want, name), table("filter", head[c], op, want), [head] + [r for r in body if test(r[c])])
    limit = rng.choice(["1", "2.5", "-1", "1e3"])
    for op, test in [("<", lambda x: x < float(limit)), ("<=", lambda x: x <= float(limit)), (">", lambda x: x > float(limit)), (">=", lambda x: x >= float(limit))]:
        check("gabcsv", "filter %s %s, %s" % (op, limit, name), table("filter", head[c], op, limit), [head] + [r for r in body if number(r[c]) is not None and test(number(r[c]))])
    check("gabcsv", "sort, " + name, table("sort", head[c]), [head] + sorted(body, key=lambda r: r[c].encode()))
    check("gabcsv", "sort -r, " + name, table("sort", head[c], "-r"), [head] + sorted(body, key=lambda r: r[c].encode(), reverse=True))
    if all(number(r[c]) is not None or r[c] == "" for r in body):
        for more, back in [([], False), (["-r"], True)]:
            check("gabcsv", "sort -g, " + name, table("sort", head[c], "-g", *more), [head] + sorted(body, key=lambda r: -math.inf if r[c] == "" else number(r[c]), reverse=back))
    else: check("gabcsv", "sort -g of texts is refused, " + name, run("gabcsv", *flags, "sort", head[c], "-g", data=data)[:2], (b"", 2))
    out = run("gabcsv", *flags, "stats", head[c], data=data)[0].decode()
    got = dict(line.split() for line in out.splitlines())
    numbers = [number(r[c]) for r in body if number(r[c]) is not None]
    theirs = {"count": len(numbers)}
    if numbers: theirs.update({"sum": math.fsum(numbers), "min": min(numbers), "max": max(numbers), "mean": statistics.fmean(numbers), "median": statistics.median(numbers), "stddev": statistics.pstdev(numbers)})
    empty = sum(r[c] == "" for r in body)
    if empty: theirs["empty"] = empty
    if len(body) - len(numbers) - empty: theirs["other"] = len(body) - len(numbers) - empty
    near = set(got) == set(theirs) and all(math.isclose(float(got[k]), theirs[k], rel_tol=1e-9, abs_tol=1e-9) for k in theirs)
    check("gabcsv", "stats, " + name, "as expected" if near else got, "as expected" if near else theirs)
    objects = [dict(zip(head, r)) for r in body]
    out = run("gabcsv", *flags, "to-json", data=data)[0]
    check("gabcsv", "to-json, " + name, json.loads(out or b"0"), objects)
    lines = run("gabcsv", *flags, "to-json", "-l", data=data)[0]
    check("gabcsv", "to-json -l, " + name, [json.loads(l) for l in lines.splitlines()], objects)
    typed = json.loads(run("gabcsv", *flags, "to-json", "-g", data=data)[0] or b"0", parse_int=lambda s: ("n", s), parse_float=lambda s: ("n", s))
    is_json = lambda s: re.fullmatch(r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?", s)
    check("gabcsv", "to-json -g, " + name, typed, [{k: ("n", v) if is_json(v) else v for k, v in o.items()} for o in objects])
    if body:
        for text in (out, lines): check("gabcsv", "from-json, " + name, read(run("gabcsv", "from-json", data=text)[0]), rows)
    tabs = run("gabcsv", *flags, "to-tsv", data=data)[0]
    check("gabcsv", "to-tsv, " + name, read(tabs, "\t"), rows)
    check("gabcsv", "from-tsv, " + name, read(run("gabcsv", "from-tsv", data=tabs)[0]), rows)
    check("gabcsv", "headers, " + name, run("gabcsv", *flags, "headers", data=data)[0].decode(), "".join("%d\t%s\n" % (i + 1, h) for i, h in enumerate(head)))
    check("gabcsv", "-H count, " + name, run("gabcsv", *flags, "-H", "count", data=data)[0], b"%d\n" % len(rows))
    check("gabcsv", "-H select, " + name, table("-H", "select", str(c + 1)), [[r[c]] for r in rows])

def check_gabcsv():
    for k in range(60):
        wide = rng.randrange(1, 6)
        head = rng.sample(["id", "name", "a b", "x,y", "é", "n", 'q"q', "last"], wide)
        some = FIELDS if k % 2 else [f for f in FIELDS if number(f) is not None or f == ""]
        rows = [head] + [[rng.choice(some) for _ in range(wide)] for _ in range(rng.choice([0, 1, 5, 40]))]
        # A row of one empty field is a line with nothing on it, which Python's writer puts in quotes.
        one_table(rows, (rng.choice([",", ",", "\t", ";"]), rng.choice(["\n", "\n", "\r\n"]), rng.choice([csv.QUOTE_MINIMAL, csv.QUOTE_ALL])))
    # Large ones are cut into pieces, also inside of quotes.
    for some in (FIELDS, ['a "b", c\nd,"', "\n\n\n", '""', "1"], ["1", "2.5", "", "-7", "1e3"]):
        rows = [["k", "v", "w"]] + [[str(i % 97), rng.choice(some), rng.choice(some) * rng.randrange(4)] for i in range(60000)]
        if some[0] == "1": rows = [rows[0]] + [[r[0], r[1], str(rng.random())] for r in rows[1:]]
        one_table(rows, (",", rng.choice(["\n", "\r\n"]), csv.QUOTE_MINIMAL))
    for data, why in [(b'a,b\n1,2,3\n', "a row too long"), (b'a,b\n1\n', "a row too short"), (b'a\n"x\n', "an open quote"), (b'a\nx"y\n', "a quote inside"), (b'a\n"x"y\n', "text behind a quote"), (b'a\nx\ry\n', "a lone return")]:
        big = b"a,b\n" + b"1,2\n" * 200000 + data.split(b"\n", 1)[1] + b"1,2\n" * 200000
        for text in (data, big):
            for words in (["select", "1"], ["sort", "1"], ["to-json"], ["to-tsv"], ["filter", "1", "==", "1"]):
                out, status, err = run("gabcsv", *words, data=text)
                check("gabcsv", "%s is refused by %s" % (why, words[0]), (out, status, "at byte" in err), (b"", 2, True))
    for text in [b'[{"a":[1]}]', b'[1]', b'[{"a":1}', b'{"a":1}x']: check("gabcsv", "from-json of %r is refused" % text, run("gabcsv", "from-json", data=text)[:2], (b"", 2))
    check("gabcsv", "from-json with other keys", run("gabcsv", "from-json", data=b'{"a":1,"b":null}\n{"c":true,"a":"x,y"}')[0], b'a,b,c\n1,,\n"x,y",,true\n')
    for data, rows in [(b"a\n1\n\r", 1), (b"a\n1\n2\r", 2), (b"a\n1\n\r\n", 1)]: check("gabcsv", "count of %r" % data, run("gabcsv", "count", data=data)[0], b"%d\n" % rows)
    check("gabcsv", "a sum beyond all numbers", b"sum     inf\n" in run("gabcsv", "stats", "a", data=b"a\n1e308\n1e308\n")[0], True)
    check("gabcsv", "two columns with one name", run("gabcsv", "select", "a", data=b"a,a\n1,2\n")[1], 2)

# loc

# For each language: line comments, block comment, whether blocks nest, and the texts that hide comments. A text is
# (start, end, what a backslash hides, whether it goes on behind the line's end).
Q, A = ('"', '"', True, False), ("'", "'", True, False)
QQ, AA = ('"', '"', True, True), ("'", "'", True, True)
RAW_A = ("'", "'", False, True)
C = (["//"], ("/*", "*/"), False)
KINDS = {
    "c": C + ([Q, "char"],), "h": C + ([Q, "char"],), "cpp": C + (["c++ raw", Q, "char"],), "java": C + ([('"""', '"""', True, True), Q, "char"],),
    "rs": (["//"], ("/*", "*/"), True, ["rust raw", QQ, "char"]), "blood": (["//"], None, False, ["rust raw", QQ, "char"]),
    "js": C + ([Q, A, ("`", "`", True, True)],), "ts": C + ([Q, A, ("`", "`", True, True)],), "go": C + ([Q, "char", ("`", "`", False, True)],),
    "py": (["#"], None, False, [('"""', '"""', True, True), ("\'\'\'", "\'\'\'", True, True), Q, A]),
    "sh": (["#"], None, False, [QQ, RAW_A, "escape", "word"]), "rb": (["#"], None, False, [QQ, AA, "escape"]),
    "lua": (["--"], ("--[[", "]]"), False, [("[[", "]]", False, True), Q, A]), "sql": (["--"], ("/*", "*/"), False, [RAW_A, ('"', '"', False, True)]),
    "html": ([], ("<!--", "-->"), False, []), "css": ([], ("/*", "*/"), False, [Q, A]), "json": ([], None, False, [Q]), "md": ([], None, False, []),
    "toml": (["#"], None, False, [('"""', '"""', True, True), ("\'\'\'", "\'\'\'", False, True), Q, ("'", "'", False, False)]),
    "yml": (["#"], None, False, ["word", "quotes at a word's start", Q, ("'", "'", False, False)]),
    "hs": (["--"], ("{-", "-}"), True, [Q, "char"]), "ml": ([], ("(*", "*)"), True, [QQ, "char"]), "tex": (["%"], None, False, ["escape"]),
    "zig": (["//"], None, False, ["zig lines", Q, "char"]), "php": (["//", "#"], ("/*", "*/"), False, [QQ, AA]),
    "nix": (["#"], ("/*", "*/"), False, [("\'\'", "\'\'", False, True), QQ]), "swift": (["//"], ("/*", "*/"), True, ["swift raw", ('"""', '"""', True, True), Q]),
}
BLANK = " \t\r\v\f"

def marks(text, kind):
    """One mark for each character: c for a comment, x for everything else."""
    lines, block, nests, texts = KINDS[kind]
    out, i, n = [], 0, len(text)
    def take(j, mark):
        nonlocal i
        j = min(j, n)
        out.append(mark * (j - i)); i = j
    def line_end(j):
        e = text.find("\n", j)
        return n if e < 0 else e
    def behind(end, j):
        e = text.find(end, j)
        return n if e < 0 else e + len(end)
    while i < n:
        before = text[i - 1] if i else "\n"
        starts = before in BLANK + "\n;&|()" if "quotes at a word's start" not in texts else before in BLANK + "\n[{(,:"
        if block and text.startswith(block[0], i):
            deep, j = 1, i + len(block[0])
            while j < n and deep:
                if text.startswith(block[1], j): deep -= 1; j += len(block[1])
                elif nests and text.startswith(block[0], j): deep += 1; j += len(block[0])
                else: j += 1
            take(j, "c"); continue
        if any(text.startswith(l, i) for l in lines) and (starts or "word" not in texts): take(line_end(i), "c"); continue
        if text[i] == "\\" and "escape" in texts: take(i + 2, "x"); continue
        if "zig lines" in texts and text.startswith("\\\\", i): take(line_end(i), "x"); continue
        raw = None
        if "rust raw" in texts: raw = re.compile(r'r(#*)"').match(text, i)
        if "swift raw" in texts: raw = re.compile(r'(#+)"').match(text, i)
        if raw: take(behind('"' + raw.group(1), raw.end()), "x"); continue
        if "c++ raw" in texts:
            raw = re.compile(r'R"([^()\\\s"]{0,16})\(').match(text, i)
            if raw: take(behind(")" + raw.group(1) + '"', raw.end()), "x"); continue
        if text[i] == "'" and "char" in texts:
            one = re.compile(r"'(?:[^\\\n']|\\.[^\n']*)'").match(text, i)
            take(one.end() if one else i + 1, "x"); continue
        for t in texts:
            if isinstance(t, str) or not text.startswith(t[0], i) or ("quotes at a word's start" in texts and not starts): continue
            j = i + len(t[0])
            while j < n:
                if t[2] and text[j] == "\\": j += 2
                elif text.startswith(t[1], j): j += len(t[1]); break
                elif text[j] == "\n" and not t[3]: break
                else: j += 1
            take(j, "x"); break
        else: take(i + 1, "x")
    return "".join(out)

def plain_count(data, kind):
    text = data.decode("utf-8", "surrogateescape")
    if text.startswith("\ufeff"): text = text[1:]
    m = marks(text, kind)
    lines = code = comments = at = 0
    for line in re.findall(r"[^\n]*\n|[^\n]+", text):
        seen = {m[at + k] for k, c in enumerate(line) if c not in BLANK + "\n"}
        at += len(line); lines += 1
        if "x" in seen: code += 1
        elif seen: comments += 1
    return [lines, code, comments, lines - code - comments]

BITS = ["\n", "\n", "\n", "\n\n", " ", "  \t", "\r\n", "x", "foo(1)", "'", '"', "`", "\\", "\\\\", "//", "/*", "*/", "/", "*", "#", "##", "--", "--[[", "]]", "[[", "{-", "-}", "(*", "*)", "<!--", "-->", "%",
    '"""', "\'\'\'", "''", "r#\"", "\"#", "r\"", "R\"x(", ")x\"", "R\"(", ")\"", "#\"", "'a'", "'\\n'", "'\"'", "'é'", "é", "don't", "\\\n", ":", ", ", "// c", "# c", "/* c */ y", "/* c */", "z // c"]

def filler():
    """What lies between signs, so that they fall on every place of a block and texts go over its edge."""
    return rng.choice(["a", "a", " ", "\t ", "ab ", "a\n", " \n"]) * rng.choice([1, 2, 7, 15, 31, 33, 62, 63, 64, 65, 130])

def check_loc():
    top = tempfile.mkdtemp(prefix="loc")
    try:
        want = {}
        for k in range(6000):
            kind = rng.choice(sorted(KINDS))
            own = [b for l in (KINDS[kind][0], KINDS[kind][1] or ()) for b in l] or ["x"]
            long = rng.choice([0, 0, 0.3])
            text = "".join(filler() if rng.random() < long else rng.choice(own if rng.random() < 0.2 else BITS) for _ in range(rng.choice([0, 1, 5, 30, 200])))
            folder = os.path.join(top, "d%d" % (k % 37)); os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, "f%d.%s" % (k, kind))
            data = text.encode()
            if k % 50 == 0: data = b"\xef\xbb\xbf" + data
            with open(path, "wb") as f: f.write(data)
            want[path] = plain_count(data, kind)
        for name, data in [("notes.unknown", b"a\nb\n"), ("pic.c", b"\x00\x01\n" * 9), (".hidden.c", b"int x;\n"), ("out/gone.c", b"int x;\n"), (".ignore", b"out\n")]:
            path = os.path.join(top, name); os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f: f.write(data)
        compare_loc(top, want)
        for flag, more in [("-a", {".hidden.c", "out/gone.c"})]:
            total = json.loads(run("loc", "--json", flag, top)[0])["total"]
            check("loc", "hidden and ignored files with -a", total["files"], len(want) + len(more))
        got = json.loads(run("loc", "--json", "-t", "rust,py", top)[0])
        check("loc", "only some languages", sorted(l["name"] for l in got["languages"]), ["Python", "Rust"])
    finally: shutil.rmtree(top)
    # Real files: this repository.
    root = os.path.join(HERE, "..")
    want = {}
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True).stdout.decode().split("\0")
    for name in listed:
        kind = name.rsplit(".", 1)[-1]
        path = os.path.join(root, name)
        if kind in KINDS and os.path.isfile(path) and not any(p.startswith(".") for p in name.split("/")):
            with open(path, "rb") as f: want[path] = plain_count(f.read(), kind)
    compare_loc(root, want, True)
    check("loc", "a folder that isn't there", run("loc", "/no/such")[:2], (b"", 2))

def compare_loc(top, want, some=False):
    """Every file by itself, and the sums."""
    got = json.loads(run("loc", "--json", "--files", top)[0])
    ours = {f["path"]: [f[k] for k in ("lines", "code", "comments", "blanks")] for f in got["files"]}
    for path in sorted(want): check("loc", path + (":\n" + open(path, encoding="utf-8", errors="replace", newline="").read()[:300] if len(want) and ours.get(path) != want[path] else ""), ours.get(path), want[path])
    if not some: check("loc", "the files", sorted(ours), sorted(want))
    for k, name in enumerate(("lines", "code", "comments", "blanks")):
        check("loc", "all " + name, got["total"][name], sum(v[k] for v in ours.values()))
        check("loc", "all %s by language" % name, sum(l[name] for l in got["languages"]), got["total"][name])

# pick

PARTS = ["foo", "bar", "Foo", "Bar", "main", "test", "README", "src", "lib", "x", "a", "b", "1", "23", "v2", "HTTPServer", "fooBar", "é", "Ünï", "日本", "Straße", "K"]
JOINS = ["", "", "/", "_", "-", ".", " ", ":", ",", "|", "  ", "\t", "'", "$", "^", "!", "\\"]

def one_line(): return "".join(rng.choice(PARTS) + rng.choice(JOINS) for _ in range(rng.choice([0, 1, 2, 3, 5, 9])))

def one_term():
    text = rng.choice(PARTS + ["fb", "fbr", "mt", "sl", "o", "oo", "ar", "rm", "hs", "f1", "a/b", "main.", "src/", "É", "fB"])
    if rng.random() < 0.25: text = "".join(c for c in text + rng.choice(PARTS) if rng.random() < 0.7) or "a"
    if rng.random() < 0.5: return text
    return rng.choice(["'%s", "'%s'", "^%s", "%s$", "^%s$", "!%s", "!^%s", "!%s$", "!'%s", "!'%s'", "%s\\ ", "\\ %s", "!^%s$", "'%s$", "$%s"]) % text

ODD = ["", " ", "|", "a |", "| a", "!", "'", "^", "$", "^$", "''", "!$", "a  b", " a ", "\\", "a\\ b", "a | b | c d", "a b | c", "!a | b", "''" + "'"]

def check_pick():
    def same(query, data, *flags):
        ours, status, err = run("pick", *flags, "--", query, data=data)
        more = {"-e": ["-e"], "-i": ["-i"], "-c": ["+i"], "-u": ["+s"], "-0": ["--read0", "--print0"]}
        p = subprocess.run(["fzf", "--literal", *[m for f in flags for m in more[f]], "--filter", query], input=data, capture_output=True)
        # fzf prints a byte that isn't UTF-8 as a question mark, pick prints it as it is.
        check("pick", "%r %s in %r" % (query, flags, data[:300]), (status, ours.decode("utf-8", "replace")), (p.returncode, p.stdout.decode("utf-8", "replace")))
    if shutil.which("fzf"):
        for k in range(1200):
            lines = [one_line() for _ in range(rng.choice([1, 3, 20, 200]))]
            query = " ".join(one_term() for _ in range(rng.choice([1, 1, 1, 2, 3])))
            if rng.random() < 0.1: query += " | " + one_term()
            if rng.random() < 0.05: query = rng.choice(ODD)
            data = "\n".join(lines).encode() + (b"\n" if rng.random() < 0.8 else b"")
            if rng.random() < 0.03: data = data.replace("é".encode(), b"\xe9")
            flags = [f for f in ("-e", "-i", "-c", "-u") if rng.random() < 0.1]
            if "-i" in flags and "-c" in flags: flags.remove("-c")
            if rng.random() < 0.05: flags.append("-0"); data = data.replace(b"\n", b"\0")
            same(query, data, *flags)
        # Long lines are scored in another way, and large inputs are shared among workers.
        for size in (300, 20000, 60000):
            data = "\n".join("".join(rng.choice("abc/ _Ax") for _ in range(rng.randrange(size))) for _ in range(30)).encode()
            for query in ("abc", "ax/bA", "'abca", "cccccccccc", "^a c$"): same(query, data)
        data = "\n".join("%s %d" % (one_line(), i) for i in range(200000)).encode()
        for query in ("fb", "main 1", "'src !x", "1", "^foo 9$", "nothere", "!a", "é"): same(query, data)
    else: print("pick: fzf isn't installed, so only its own rules are checked")
    data = b"xfoo\nfoobar\nf-o-o\nfoo\nbar\n"
    check("pick", "the best first", run("pick", "foo", data=data)[0], b"foo\nfoobar\nf-o-o\nxfoo\n")
    check("pick", "only the best", run("pick", "-n", "2", "foo", data=data)[0], b"foo\nfoobar\n")
    check("pick", "nothing found", run("pick", "zzz", data=data)[:2], (b"", 1))
    many = "\n".join("%s %d" % (one_line(), i) for i in range(100000)).encode()
    full = run("pick", "fb", data=many)[0].splitlines(True)
    for n in (1, 10, 5000): check("pick", "the first %d of many" % n, run("pick", "-n", str(n), "fb", data=many)[0], b"".join(full[:n]))

    # A large file as standard input is mapped, a pipe is read. Both must be left at their end.
    with tempfile.TemporaryDirectory() as top:
        for name, data in [("large", many), ("open end", many + b" fb"), ("small", many[:9000]), ("empty", b"")]:
            path = os.path.join(top, name)
            with open(path, "wb") as f: f.write(data)
            for query in ("fb", "main 1"):
                want = run("pick", query, data=data)[:2]
                check("pick", "%s, a file by its name" % name, run("pick", query, path)[:2], want)
                for skip in (0, 7000):
                    with open(path, "rb") as f:
                        os.lseek(f.fileno(), skip, os.SEEK_SET)
                        p = subprocess.run([os.path.join(BIN, "pick"), query], stdin=f, capture_output=True)
                        check("pick", "%s from byte %d as standard input" % (name, skip), (p.stdout, p.returncode), run("pick", query, data=data[skip:])[:2] if skip else want)
                        check("pick", "%s is left at its end" % name, os.lseek(f.fileno(), 0, os.SEEK_CUR), max(len(data), skip))

# race

def rank(n):
    """How many of n ratios lie outside of the range on each side: at most 1 in 100 for both."""
    k, sum = 0, 0.0
    while k < n:
        sum += math.comb(n, k) * 0.5 ** n
        if 2 * sum > 0.01: break
        k += 1
    return k

def check_race():
    top = tempfile.mkdtemp(prefix="race")
    try:
        log = os.path.join(top, "log")
        def order(count, *flags):
            open(log, "w").close()
            out, status, err = run("race", *flags, *["echo %s >> %s" % ("abc"[i], log) for i in range(count)])
            with open(log) as f: return f.read().replace("\n", ""), status
        check("race", "they take turns", order(3, "-w", "1", "-r", "4"), ("abc" + "abc" + "cba" + "abc" + "cba", 0))
        check("race", "no warm-up", order(2, "-w", "0", "-r", "3"), ("abbaab", 0))
        check("race", "one command", order(1, "-w", "2", "-r", "5"), ("a" * 7, 0))
        check("race", "a failure ends it", order(1, "false"), ("", 1))
        out, status, err = run("race", "-r", "3", "true", "exit 7")
        check("race", "a failure is told", (out, status, "exit 7" in err and "status 7" in err), (b"", 1, True))
        out, status, err = run("race", "-r", "3", "true", "/no/such/thing")
        check("race", "a command that isn't there", (out, status, "/no/such/thing" in err), (b"", 1, True))
        got = json.loads(run("race", "-i", "-r", "3", "--json", "true", "exit 7")[0])
        check("race", "a failure can be let through", [r["statuses"] for r in got["results"]], [[0, 0, 0], [7, 7, 7]])
        got = json.loads(run("race", "-i", "-r", "2", "--json", "true", "kill -9 $$")[0])
        check("race", "a signal", got["results"][1]["statuses"], [137, 137])
        marks = os.path.join(top, "marks")
        run("race", "-w", "1", "-r", "2", "-p", "echo p >> " + marks, "echo a >> " + marks, "echo b >> " + marks)
        with open(marks) as f: check("race", "what to run before each", f.read().replace("\n", ""), "papbpapbpbpa")
        for commands, runs in [(["sleep 0.06", "sleep 0.02"], 10), (["sleep 0.02", "true", "sleep 0.02"], 12), (["true", "true"], 40), (["true", "true"], 5)]:
            got = json.loads(run("race", "-r", str(runs), "--json", *commands)[0])
            check("race", "the commands", [r["command"] for r in got["results"]], commands)
            for r in got["results"]:
                t = r["times"]
                near = len(t) == runs and all(math.isclose(r[k], v, rel_tol=1e-6) for k, v in [("median", statistics.median(t)), ("min", min(t)), ("max", max(t)), ("mean", statistics.fmean(t))])
                check("race", "the numbers of %s" % r["command"], near, True)
                wait = float(r["command"].split()[1]) if "sleep" in r["command"] else 0
                check("race", "%s takes its time" % r["command"], wait <= min(t) and min(t) < wait + 0.5, True)
            medians = [r["median"] for r in got["results"]]
            best = medians.index(min(medians))
            check("race", "the fastest", got["fastest"], best)
            for c in got["comparisons"]:
                a, b = got["results"][best]["times"], got["results"][c["index"]]["times"]
                ratios = sorted(y / x for x, y in zip(a, b))
                k = rank(runs)
                low, high = (ratios[k - 1], ratios[runs - k]) if k else (None, None)
                right = math.isclose(c["ratio"], statistics.median(ratios), rel_tol=1e-6) and c["differs"] == (k > 0 and not low <= 1 <= high)
                if k: right = right and math.isclose(c["low"], low, rel_tol=1e-6) and math.isclose(c["high"], high, rel_tol=1e-6)
                else: right = right and c["low"] is None and c["high"] is None
                check("race", "comparing %s in %d rounds" % (commands, runs), right or c, True)
        check("race", "a large difference is seen", b"noise" in run("race", "-r", "10", "sleep 0.06", "sleep 0.01")[0], False)
        # By its rule, 1 in 100 such races is judged wrong.
        calm = sum(b"within the noise" in run("race", "-r", "15", "sleep 0.01", "sleep 0.01")[0] for _ in range(5))
        check("race", "no difference between a command and itself", calm >= 4, True)
        busy = json.loads(run("race", "-r", "3", "--json", sys.executable + " -c \"while __import__('time').process_time() < 0.2: pass\"")[0])["results"][0]
        check("race", "processor time", 0.15 < busy["user"] + busy["system"] < 0.6, True)
        start = time.time()
        got = json.loads(run("race", "--json", "sleep 0.01")[0])
        check("race", "without -r at least ten rounds and three seconds", len(got["results"][0]["times"]) >= 10 and 3 <= time.time() - start < 6, True)
        check("race", "no command", run("race")[:2], (b"", 2))
        check("race", "no rounds", run("race", "-r", "0", "true")[:2], (b"", 2))
    finally: shutil.rmtree(top)

CHECKS = {"gabcsv": check_gabcsv, "loc": check_loc, "pick": check_pick, "race": check_race}

def main():
    for tool in WANTED:
        start = time.time()
        CHECKS[tool]()
        print("%s: %d checks. %.0f s" % (tool, count.get(tool, 0), time.time() - start))
    print("%d different" % len(wrong))
    sys.exit(1 if wrong else 0)

if __name__ == "__main__": main()
