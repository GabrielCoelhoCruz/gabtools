#!/usr/bin/env python3
"""Checks gabcat against what it was given, Python's tokenize, git, and colours written down by hand.

Usage: cat_check.py [FOLDER WITH THE TOOL] [--seed N] [--files FOLDER]...

Without the colour codes the output has to be the input, for every file below the folders (else this repository and
Python's library), for random bytes and for texts cut in bad places. One processor and several have to agree.
"""
import io, itertools, keyword, os, pty, random, re, select, subprocess, sys, tempfile, time, tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
SEED, FOLDERS = 1, []
if "--seed" in args: i = args.index("--seed"); SEED = int(args[i + 1]); del args[i:i + 2]
while "--files" in args: i = args.index("--files"); FOLDERS.append(args[i + 1]); del args[i:i + 2]
FOLDERS = FOLDERS or [os.path.join(HERE, ".."), os.path.dirname(os.__file__)]
TOOL = os.path.join(os.path.abspath(args[0] if args else os.path.join(HERE, "..", "bin")), "gabcat")
rng = random.Random(SEED)
count, wrong = {}, []
ENV = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "PAGER", "LESS", "COLORFGBG")}

def check(group, what, ours, theirs):
    count[group] = count.get(group, 0) + 1
    if ours == theirs: return True
    wrong.append(what)
    if len(wrong) <= 20: print("DIFFERENT %s: %s\n   expected %r\n   got      %r" % (group, what, theirs if not isinstance(theirs, bytes) else theirs[:300], ours if not isinstance(ours, bytes) else ours[:300]))
    return False

def run(*words, data=b"", env={}, cwd=None, one=False):
    p = subprocess.run([TOOL, *words], input=data, capture_output=True, env={**ENV, **env}, cwd=cwd, preexec_fn=(lambda: os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})) if one else None)
    return p.stdout, p.returncode, p.stderr.decode("utf-8", "replace")

KINDS = {90: "comment", 92: "text", 95: "number", 91: "word", 96: "type", 93: "call", 94: "key", 33: "meta", 36: "head", 32: "added", 31: "removed", 35: "constant"}
CODE = re.compile(rb"\x1b\[(\d\d)m")

def spans(out, text):
    """What was coloured, as (from, to, kind) in the text, or a word about what is wrong."""
    i = j = 0
    found, open_ = [], None
    while True:
        k = out.find(b"\x1b", j)
        if k < 0: k = len(out)
        if out[j:k] != text[i:i + k - j]: return "other bytes near %d" % i
        if open_ is not None and b"\n" in out[j:k]: return "a colour goes over a line end near %d" % i
        i += k - j; j = k
        if j == len(out): break
        m = CODE.match(out, j)
        if m and (text[i:i + 1] != b"\x1b" or text[i:i + 5] != m[0]):
            n = int(m[1])
            if n == 39:
                if open_ is None: return "a colour ends that never began, near %d" % i
                if i == open_[0]: return "nothing is coloured at %d" % i
                found.append((*open_[:1], i, open_[1])); open_ = None
            elif n in KINDS and open_ is None: open_ = (i, KINDS[n])
            else: return "a code %d near %d" % (n, i)
            j = m.end()
        elif text[i:i + 1] == b"\x1b": i += 1; j += 1
        else: return "an escape near %d" % i
    if i != len(text): return "it ends at %d of %d" % (i, len(text))
    return found if open_ is None else "a colour stays open"

def same_text(group, what, text, *words, path=None):
    out, status, err = run("--color", "always", *words, *([path] if path else []), data=b"" if path else text)
    got = spans(out, text)
    check(group, what, (got if isinstance(got, str) else "fine", status, err), ("fine", 0, ""))
    return out, got

NAMES = [re.split(r"\s{2,}|\s(?=\.)", l)[0] for l in run("--languages")[0].decode().splitlines()]
WANTED = "C,C++,Rust,Zig,Go,Java,Blood,JavaScript,TypeScript,TSX,Python,Shell,SQL,JSON,YAML,TOML,INI,Markdown,HTML,XML,CSS,Dockerfile,Makefile,Diff".split(",")
check("languages", "all are there", [w for w in WANTED if w not in NAMES], [])

# Colours written down by hand: a text, and its tokens in order.
CASES = [
    ("c", 'int main(void) { /* a "b" */ return 0x1F; } // end\n', "type:int call:main type:void comment:/* a \"b\" */ word:return number:0x1F comment:// end"),
    ("c", "#include <stdio.h>\n#  define A 'x'\nchar c = '\\'';\n", "meta:#include text:<stdio.h> meta:#  define type:A text:'x' type:char text:'\\''"),
    ("c", 'char *s = "a\\"b\\\n c"; /* one\n two */ x = 1.5e-3f;\n', 'type:char text:"a\\"b\\ text: c" comment:/* one comment: two */ number:1.5e-3f'),
    ("c++", 'auto s = R"x(a )" b)x"; int n = 1\'000;\n', "word:auto text:R\"x(a )\" b)x\" type:int number:1'000"),
    ("rust", "fn f<'a>(x: &'a str) -> char { 'x' /* a /* b */ c */ }\n", "word:fn type:'a type:'a type:str type:char text:'x' comment:/* a /* b */ c */"),
    ("rust", '#[derive(Debug)]\nlet s = r#"a "b" c"#; println!("{}", 1..2);\n', 'meta:#[derive(Debug)] word:let text:r#"a "b" c"# call:println! text:"{}" number:1 number:2'),
    ("zig", 'const s =\n    \\\\a "b\n;\nconst b = @import("std"); // c\n', 'word:const text:\\\\a "b word:const meta:@import text:"std" comment:// c'),
    ("go", "s := `a\\` + \"b\"\nvar r rune = '\\n'\n", "text:`a\\` text:\"b\" word:var type:rune text:'\\n'"),
    ("java", '@Override\nString s = """\n  a "b"\n  """;\nif (x == null) return;\n', 'meta:@Override type:String text:""" text:  a "b" text:  """ word:if constant:null word:return'),
    ("blood", '/// A doc.\npub fn f(x: u64) -> str fails { E } { "a $x" }\n@derive(Copy)\n', 'comment:/// A doc. word:pub word:fn call:f type:u64 type:str word:fails type:E text:"a $x" meta:@derive type:Copy'),
    ("js", "const r = /a\\/[/]b/g, d = a / b / c;\n", "word:const text:/a\\/[/]b/g"),
    ("js", "let s = `a ${f(`b ${1}`)} c`; // d\n", "word:let text:`a  call:f text:`b  number:1 text:` text: c` comment:// d"),
    ("c", "x = 0x1.8p-3 + 1.f;\n", "number:0x1.8p-3 number:1.f"),
    ("js", "f(null, undefined, 0b11n)\n", "call:f constant:null constant:undefined number:0b11n"),
    ("ts", "type A = Map<string, number>;\n", "word:type type:A type:Map type:string type:number"),
    ("tsx", 'const x = <a href="b" on={() => 1}>it\'s {n + 2} <br/></a>; let y = 3;\n', 'word:const word:a key:href text:"b" key:on number:1 number:2 word:br word:a word:let number:3'),
    ("tsx", "if (a < b) { return 1 }\n", "word:if word:return number:1"),
    ("python", '@wraps\ndef f(x: int = 1) -> None:\n    """a\n    b"""\n    return f"{x!r:>{w}}" # c\n', 'meta:@wraps word:def call:f number:1 constant:None text:"""a text:    b""" word:return text:f"{x!r:>{w}}" comment:# c'),
    ("python", "match x:\n    case 1: pass\nmatch = case\n", "word:match word:case number:1 word:pass"),
    ("sh", "for f in *.c; do echo \"$f\" '#' $1 ${a#b} # c\ndone\n", "word:for word:in word:do text:\"$f\" text:'#' meta:$1 meta:${a#b} comment:# c word:done"),
    ("sh", "cat <<'E' | wc -l\nif $x\n  E\nE\nfi\n", "meta:<<'E' text:if $x text:  E meta:E word:fi"),
    ("sql", "SELECT count(*), 'it''s' FROM t -- c\nwhere a = NULL /* b */;\n", "word:SELECT call:count text:'it' text:'s' word:FROM comment:-- c word:where constant:NULL comment:/* b */"),
    ("json", '{"a": [1, -2.5e3, "b", true, null]}\n', 'key:"a" number:1 number:2.5e3 text:"b" constant:true constant:null'),
    ("yaml", "a: 1 # c\n- b: \"x: y\"\n  c: |\n    # no\n     a: 1\n  d: yes\ne: [f, 2, {g: ~}]\nh: a#b\n", 'key:a number:1 comment:# c key:b text:"x: y" key:c meta:| text:# no text:a: 1 key:d constant:yes key:e number:2 key:g constant:~ key:h'),
    ("yaml", "---\na: &x !t 'it''s\n  b'\nc: *x\n", "meta:--- key:a meta:&x meta:!t text:'it' text:'s text:  b' key:c meta:*x"),
    ("toml", '[a.b]\nc.d = 1979-05-27T07:32:00Z # e\n"f g" = """\nx = 1"""\nh = [ 1, true ]\n', 'head:[a.b] key:c key:d number:1979-05-27T07:32:00Z comment:# e key:"f g" text:""" text:x = 1""" key:h number:1 constant:true'),
    ("ini", "; c\n[a b]\nkey one = 12\nother=\"x\"\nlast = some text\n", "comment:; c head:[a b] key:key one number:12 key:other text:\"x\" key:last"),
    ("markdown", "# A\n- b `c` [d](e)\n```sh\n# no\n```\n> q\n1. x\n", "head:# A word:- text:`c` key:e meta:```sh text:# no meta:``` comment:> q word:1."),
    ("html", '<!-- a\n b --><p class="c" id=d>e &amp; f</p>\n<script>let x = "</p>"; // y</script>\n<style>a { color: red }</style>\n', 'comment:<!-- a comment: b --> word:p key:class text:"c" key:id text:d constant:&amp; word:p word:script word:let text:"</p>" comment:// y word:script word:style key:color word:style'),
    ("xml", '<?xml version="1.0"?>\n<a:b c=\'d\'><![CDATA[<x>]]></a:b>\n', "meta:<?xml version=\"1.0\"?> word:a:b key:c text:'d' text:<![CDATA[<x>]]> word:a:b"),
    ("css", '@media x { a:hover { color: #ff0011; width: 10px; margin: 5% } } /* c */\n', "meta:@media key:color number:#ff0011 key:width number:10px key:margin number:5% comment:/* c */"),
    ("dockerfile", "FROM a:1 AS b\nRUN echo from \\\n  copy\n# c\nENV A=$B\n", "word:FROM number:1 word:AS word:RUN comment:# c word:ENV meta:$B"),
    ("makefile", "A := $(wildcard *.c)\nall: b # c\n\techo $@\nifeq (a,b)\nendif\n", "key:A meta:$(wildcard call:all comment:# c meta:$@ word:ifeq word:endif"),
    ("diff", "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-- a\n+b\n c\n", "head:diff --git a/x b/x head:--- a/x head:+++ b/x meta:@@ -1 +1 @@ removed:-- a added:+b"),
]
for lang, text, want in CASES:
    data = text.encode()
    _, got = same_text("cases", lang, data, "-l", lang)
    if isinstance(got, str): continue
    said = [k + ":" + data[a:b].decode() for a, b, k in got]
    check("cases", "%s %r" % (lang, text), " ".join(said), want)

# The language by name, ending or first line. The colours say which it was.
with tempfile.TemporaryDirectory() as tmp:
    for name, text, lang in [("a.PY", "x = None\n", "python"), ("Dockerfile.dev", "FROM a\n", "dockerfile"), ("GNUmakefile", "a: b\n", "makefile"), ("x", "#!/usr/bin/env -S python3.12 -u\nx = None\n", "python"),
                             ("y", "#!/bin/bash\nif x; then y; fi\n", "sh"), ("z", "<?xml version='1.0'?>\n<a/>\n", "xml"), ("w", "just None, if text\n", "text"), ("v.txt", "#!/bin/sh\nif x\n", "text"), (".bashrc", "if x\n", "sh"), ("Cargo.lock", "[a]\nb = 1\n", "toml")]:
        path = os.path.join(tmp, name); open(path, "w").write(text)
        check("detection", name, run("--color", "always", path)[0], run("--color", "always", "-l", lang, path)[0])

# Python's own reader of Python.
def python_spans(text):
    lines = text.splitlines(keepends=True)
    starts = [0, *itertools.accumulate(len(l.encode()) for l in lines)]
    place = lambda p: starts[p[0] - 1] + len(lines[p[0] - 1][:p[1]].encode()) if p[0] <= len(lines) else starts[-1]
    out, deep, begun = set(), 0, 0
    for t in tokenize.generate_tokens(io.StringIO(text, newline="").readline):
        name = tokenize.tok_name[t.type]
        a, b = place(t.start), place(t.end)
        if name in ("FSTRING_START", "TSTRING_START"):
            if deep == 0: begun = a
            deep += 1; continue
        if name in ("FSTRING_END", "TSTRING_END"):
            deep -= 1
            if deep: continue
            a, kind = begun, "text"
            # Since 3.12 code between the braces may go over lines in any text. The tool only knows that behind three quotes.
            inside = text.encode()[a:b].lstrip(b"rRfFtT")
            if inside[:3] not in (b'"""', b"'''") and re.search(rb"[^\\\\]\n", inside): return None
        elif deep: continue
        elif name == "STRING": kind = "text"
        elif name == "COMMENT": kind = "comment"
        elif name == "NUMBER": kind = "number"
        elif name == "NAME" and keyword.iskeyword(t.string): kind = "constant" if t.string in ("True", "False", "None") else "word"
        else: continue
        at = a
        for part in text.encode()[a:b].split(b"\n"):
            if part: out.add((at, at + len(part), kind))
            at += len(part) + 1
    return out

files = []
for f in FOLDERS:
    for r, dirs, names in os.walk(f):
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".blood", "node_modules", "__pycache__"))
        files += [os.path.join(r, n) for n in sorted(names) if os.path.isfile(os.path.join(r, n)) and not n.endswith(".pyc")]
rng.shuffle(files)
start, seen, skipped = time.time(), 0, 0
for path in files:
    if time.time() - start > 45: break
    data = open(path, "rb").read()
    if len(data) > 20_000_000: continue
    seen += 1
    _, got = same_text("files", path, data, path=path)
    if path.endswith(".py") and not isinstance(got, str):
        try: want = python_spans(data.decode())
        except Exception: continue
        if want is None: skipped += 1; continue
        ours = {x for x in got if x[2] in ("comment", "text", "number", "word", "constant") and data[x[0]:x[1]] not in (b"match", b"case")}
        off = sorted(want ^ ours)[:3]
        check("tokenize", path, [(data[a:b][:60], k, (a, b, k) in ours) for a, b, k in off], [])
print("%d of %d files, %d Python files left out of tokenize: code over several lines in a one-line text" % (seen, len(files), skipped))

# Random bytes, and pieces of code thrown together so that things stay open or end in odd places.
BITS = ['"', "'", "`", '"""', "'''", "/*", "*/", "//", "#", "\\", "\n", "\n", "\n", " ", " ", "\t", "\r\n", "{", "}", "${", "$(", "<", ">", "</", "/>", "<a b='", "<script>", "</script>", "<style>", "<!--", "-->", "<![CDATA[", "]]>", "r#\"", "\"#", 'R"x(', ')x"', "<<E", "<<-'E'", "E\n", "E", "'a'", "'\\''", "if", "return", "é", "\u2028", "12", "0x1f", "1.5e-3", ".5", "a.b", "a:", "- ", "|", "|\n", "[", "]", "=", "@x", "---", "```", "~~~", "key: ", "@@ -1 +1 @@", "+++ ", "%", ",", ";", "(", ")", "f\"{", "\x1b[31m", "\0", "match", "x"]
def jumble(n): return "".join(rng.choice(BITS) for _ in range(n)).encode()
for k in range(1500):
    lang = rng.choice(NAMES)
    if k % 3 == 0: data = bytes(rng.randrange(256) for _ in range(rng.randrange(300)))
    else:
        data = jumble(rng.randrange(1, 120))
        if k % 3 == 1: data = data[rng.randrange(3):len(data) - rng.randrange(3)].replace("é".encode(), rng.choice([b"\xc3", b"\xe2\x80", b"\xff", b"\xed\xa0\x80"]))
    same_text("random", "%s, seed %d, number %d: %r" % (lang, SEED, k, data[:200]), data, "-l", lang)

# One processor and several. Long comments and texts lie over the places where a large text is cut.
# Held on one processor, the tool starts no threads. The static build doesn't listen to BLOOD_THREADS.
PINS = hasattr(os, "sched_setaffinity")
if not PINS: print("one processor against several: not checked, this system can't hold a program on one")
def large(lang):
    out, size = [], 0
    while size < rng.choice([500_000, 1_200_000]):
        kind = rng.randrange(8)
        if kind == 0: x = (rng.choice(["/*", '"""', "'''", "`", "<!--", "r#\"", "x: |\n", "```\n", "<<E\n", '"', "<script>\n"]) + "\n" + "some words 12 if\n" * rng.randrange(20_000) + rng.choice(["*/", '"""', "'''", "`", "-->", "\"#", "\n```\n", "\nE\n", '"', "</script>"])).encode()
        elif kind < 3: x = jumble(rng.randrange(2_000))
        else: x = b"if (a == 1) { return f(\"b\", 'c') } // d\nkey: value # e\n[head]\n" * rng.randrange(2_000)
        out.append(x); size += len(x)
    return b"".join(out)
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "large")
    for lang in NAMES:
        for k in range(3):
            data = large(lang)
            open(path, "wb").write(data)
            out, _ = same_text("large", "%s, large, seed %d, number %d" % (lang, SEED, k), data, "-l", lang, path=path)
            if PINS: check("one or several", "%s, seed %d, number %d" % (lang, SEED, k), run("--color", "always", "-l", lang, path, one=True)[0] == out, True)
            total = data.count(b"\n")
            a = rng.randrange(1, total); b = a + rng.randrange(0, 3000)
            check("ranges", "%s, %d:%d of a large text" % (lang, a, b), run("--color", "always", "-l", lang, "-r", "%d:%d" % (a, b), path)[0], b"".join(out.splitlines(keepends=True)[a - 1:b]) if b"\r" not in out else b"\n".join(out.split(b"\n")[a - 1:b]) + (b"\n" if b <= total else b""))

    # One long line must not take long.
    for lang, text in [("json", '{"a": "b", "c": [1, 2]}, '), ("js", 'f(a/b,"c",`${d}`)=/x;'), ("css", "a{color:#fff;b:c}"), ("css", "#a"), ("sh", "$a ${b "), ("python", 'f"{" match '), ("markdown", "`a`` [b](c <d "), ("toml", "a b "), ("makefile", "a $(b "), ("c", "'\\a "), ("yaml", "[a: b, "), ("html", "<a b='c'> & "), ("rust", "#[a "), ("tsx", "=<a>/["), ("sql", "a-b 'c' "), ("dockerfile", "a $ b ")]:
        data = text.encode() * (4_000_000 // len(text)); open(path, "wb").write(data)
        same_text("long line", "%s %r" % (lang, text), data, "-l", lang, path=path)
        # Processor time, so that other programs don't matter.
        t = sum(os.times()[2:4]); run("--color", "always", "-l", lang, path); t = sum(os.times()[2:4]) - t
        check("long line", "%s %r in time" % (lang, text), "in time" if t < 2 else "%.1f s" % t, "in time")

    # Into a pipe: the bytes as they are, from files and standard input. Nothing else if something is wrong.
    data = large("c"); open(path, "wb").write(data)
    check("copy", "file", run(path)[0] == data, True)
    check("copy", "standard input", run(data=data)[0] == data, True)
    check("copy", "two files", run(path, "-", path, data=b"mid")[0] == data + b"mid" + data, True)
    check("copy", "never", run("--color", "never", path)[0] == data, True)
    check("copy", "--plain", run("--plain", path)[0] == data, True)
    check("copy", "empty", run(data=b""), (b"", 0, ""))
    check("copy", "a file that isn't there", (lambda r: (r[0] == data, r[1]))(run("nothing-here", path)), (True, 1))
    for bad in [["--plain", "-n"], ["-r", "0"], ["-r", "5:2"], ["-r", "a"], ["-r", ""], ["-r", ":"], ["-l", "nothing"], ["--color", "x"], ["--theme", "x"], ["-d", "-r", "1"], ["-d", "-H", "1"], ["-c", "x"], ["--nothing"]]:
        out, status, err = run(*bad, path)
        check("refused", " ".join(bad), (out, status, err != ""), (b"", 2, True))
    check("refused", "-d of standard input", run("-d")[:2], (b"", 1))

    # Lines: numbers, ranges and marks against the same done here.
    for k in range(400):
        text = b"".join(rng.choice([b"", b"a", b"if x: # b", b"  \tc\r", "é".encode(), b"\xff"]) + b"\n" for _ in range(rng.randrange(1, 40)))
        if rng.random() < 0.4: text = text[:-1]
        lines = text.split(b"\n"); lines = [l + b"\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
        words, want = [], set()
        for _ in range(rng.randrange(1, 4)):
            a, b = rng.randrange(1, 45), rng.randrange(0, 9)
            word, some = rng.choice([("%d" % a, range(a, a + 1)), ("%d:%d" % (a, a + b), range(a, a + b + 1)), ("%d:" % a, range(a, 99)), (":%d" % a, range(1, a + 1)), ("%d:+%d" % (a, b), range(a, a + b + 1))])
            words.append(word); want |= set(some)
        flags = [x for w in words for x in ("-r", w)]
        chosen = [(n, l) for n, l in enumerate(lines, 1) if n in want]
        check("lines", "%r %r" % (words, text), run(*flags, data=text)[0], b"".join(l for _, l in chosen))
        check("lines", "-n %r %r" % (words, text), run("-n", *flags, data=text)[0], b"".join(b"%6d\t" % n + l for n, l in chosen))
        check("lines", "-H %r %r" % (words, text), run(*(x for w in words for x in ("-H", w)), data=text)[0], b"".join((b"> " if n in want else b"  ") + l for n, l in enumerate(lines, 1)))
        whole = run("--color", "always", "-l", "python", data=text)[0].split(b"\n")
        coloured = [l + b"\n" for l in whole[:-1]] + ([whole[-1]] if whole[-1] else [])
        check("lines", "coloured %r %r" % (words, text), run("--color", "always", "-l", "python", *flags, data=text)[0], b"".join(l for n, l in enumerate(coloured, 1) if n in want))
    lines = data.split(b"\n")
    check("lines", "-n of a large text", run("-n", path)[0] == b"\n".join(b"%6d\t" % n + l for n, l in enumerate(lines, 1) if n < len(lines) or l) + (b"\n" if not lines[-1] else b""), True)
    marked = run("--color", "always", "-n", "-H", "2", "-l", "python", data=b"a\nif b\n1")[0]
    check("lines", "marked, numbered and coloured", marked, b"\x1b[90m     1\x1b[39m\ta\n\x1b[48;5;237m\x1b[90m     2\x1b[39m\t\x1b[91mif\x1b[39m b\x1b[49m\n\x1b[90m     3\x1b[39m\t\x1b[95m1\x1b[39m")

    # Invisible characters.
    check("invisible", "all sorts", run("-A", data="a b\tc\r\n\x1b\x7f\0é\u00a0\u200b\u202e\u0085".encode() + b"\xff\xc3")[0].decode(), "a·b→c␍␊\n␛␡␀é\\u{a0}\\u{200b}\\u{202e}\\u{85}\\xff\\xc3")

    # What git changed.
    repo = os.path.join(tmp, "repo"); os.mkdir(repo)
    git = lambda *w: subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@b", "-c", "commit.gpgsign=false", "-C", repo, *w], check=True, capture_output=True).stdout
    git("init", "-q")
    for k in range(40):
        old = ["line %d" % rng.randrange(30) for _ in range(rng.randrange(1, 60))]
        new = [l for l in old]
        for _ in range(rng.randrange(0, 5)):
            at = rng.randrange(len(new) + 1); act = rng.randrange(3)
            if act == 0: new.insert(at, "new %d" % rng.randrange(99))
            elif new and at < len(new):
                if act == 1: new[at] = "changed %d" % rng.randrange(99)
                elif len(new) > 1: del new[at]
        file = os.path.join(repo, "a b.txt")
        open(file, "w").write("\n".join(old) + "\n"); git("add", "-A"); git("commit", "-q", "--allow-empty", "-m", "x")
        open(file, "w").write("\n".join(new) + "\n")
        c = rng.randrange(4)
        want, near = set(), set()
        for m in re.finditer(rb"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", git("diff", "-U0", "HEAD"), re.M):
            a, n = int(m[1]), int(m[2] or 1)
            want |= set(range(a, a + n)); near |= set(range(a - c, a + n + c)) if n else set(range(a + 1 - c, a + c + 1))
        for cwd, name in [(repo, "a b.txt"), (tmp, "repo/a b.txt")]:
            check("diff", "context %d, number %d" % (c, k), run("-d", "-c", str(c), name, cwd=cwd)[0].decode(), "".join(("> " if n in want else "  ") + l + "\n" for n, l in enumerate(new, 1) if n in near))
    open(os.path.join(repo, "fresh"), "w").write("a\nb\n")
    check("diff", "a file git doesn't have", run("-d", "fresh", cwd=repo)[0], b"> a\n> b\n")
    check("diff", "outside of git", run("-d", path)[:2], (b"", 1))

    # A terminal.
    def screen(*words, env={}, rows=1000, send=b""):
        master, slave = pty.openpty()
        import fcntl, struct, termios
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, 80, 0, 0))
        attr = termios.tcgetattr(slave); attr[1] &= ~termios.OPOST; termios.tcsetattr(slave, termios.TCSANOW, attr)
        p = subprocess.Popen([TOOL, *words], stdin=subprocess.PIPE, stdout=slave, stderr=subprocess.PIPE, env={**ENV, "TERM": "xterm", **env})
        os.close(slave)
        import threading
        def feed():
            p.stdin.write(send); p.stdin.close()
        threading.Thread(target=feed).start()
        out = b""
        while True:
            ready, _, _ = select.select([master], [], [], 10)
            if not ready: p.kill(); out += b"<STUCK>"; break
            try: part = os.read(master, 65536)
            except OSError: break
            if not part: break
            out += part
        os.close(master); p.wait()
        return out
    evil = b"a\x1b]0;title\x07\x1b[2Jb\r\nc\rd\x08 \x7f " + "\u009b31m é".encode() + b" \x9b31m \xff\n"
    small = os.path.join(tmp, "evil.txt"); open(small, "wb").write(evil)
    spelled = "a^[]0;title^G^[[2Jb\r\nc^Md^H ^? \\u{9b}31m é \\x9b31m \\xff\n".encode()
    check("terminal", "escapes are spelled out", screen(small), spelled)
    check("terminal", "escapes from standard input", screen("-", send=evil), spelled)
    check("terminal", "escapes without colours", screen("--plain", small), spelled)
    for k in range(60):
        data = jumble(200) if k % 2 else bytes(rng.randrange(256) for _ in range(300))
        lang = rng.choice(NAMES)
        got = screen("-l", lang, "--no-pager", send=data)
        rest = re.sub(rb"\x1b\[(%s|39)m" % "|".join(map(str, KINDS)).encode(), b"", got)
        check("terminal", "nothing raw, %s, number %d" % (lang, k), re.findall(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|\r(?!\n)|\xc2[\x80-\x9f]", rest), [])
    py = os.path.join(tmp, "a.py"); open(py, "w").write("if x: # y\n" * 50)
    plain, colour = open(py, "rb").read(), run("--color", "always", py)[0]
    check("terminal", "colours", screen(py), colour)
    check("terminal", "NO_COLOR", screen(py, env={"NO_COLOR": "1"}), plain)
    check("terminal", "an empty NO_COLOR", screen(py, env={"NO_COLOR": ""}), colour)
    check("terminal", "NO_COLOR and always", screen("--color", "always", py, env={"NO_COLOR": "1"}), colour)
    check("terminal", "a pager for a long text", screen(py, rows=20, env={"PAGER": "sed s/^/P/"}), b"".join(b"P" + l for l in colour.splitlines(keepends=True)))
    check("terminal", "none for a short one", screen(py, rows=60, env={"PAGER": "sed s/^/P/"}), colour)
    check("terminal", "none if not wanted", screen("--no-pager", py, rows=20, env={"PAGER": "sed s/^/P/"}), colour)
    check("terminal", "a pager that leaves early", screen(py, rows=20, env={"PAGER": "head -n 1"}), colour.splitlines(keepends=True)[0])
    check("terminal", "a light ground", screen(py, env={"COLORFGBG": "0;15"}), run("--color", "always", "--theme", "light", py)[0])
    check("terminal", "a name full of escapes", run("no\x1b[2Jthing")[2].count("\x1b"), 0)
    data = large("c")[:600_000].replace(b"\x1b", b"").replace(b"\0", b""); open(path, "wb").write(data)
    check("terminal", "a large text line by line and in pieces", screen("--no-pager", "-l", "c", send=data) == screen("--no-pager", "-l", "c", path), True)

print("  ".join("%s %d" % x for x in count.items()))
print("%d checks, %d unexplained differences" % (sum(count.values()), len(wrong)))
sys.exit(1 if wrong else 0)
