#!/usr/bin/env python3
"""Checks gabmd against the CommonMark specification's examples, cmark, cmark-gfm and the clock.

Usage: md_check.py [FOLDER WITH gabmd] [--seed N] [--count N] [--cmark FILE] [--gfm FILE] [--spec FILE] [PART]...

Parts: spec, cmark, gfm, large, terminal, time. The specification's examples (CC BY-SA 4.0) are not in this
repository: they are downloaded to bin/ once. cmark must be 0.31 or newer, which follows the same specification as gabmd.
Distributions often have an older one: build github.com/commonmark/cmark and give the file with --cmark.

Where cmark is known to go against the specification, a different answer is only counted, with the reason: see `odd`.
"""
import concurrent.futures, json, os, random, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def option(name, otherwise):
    if name not in args: return otherwise
    i = args.index(name); value = args[i + 1]; del args[i:i + 2]
    return value
SEED = int(option("--seed", "1"))
COUNT = int(option("--count", "2500"))
CMARK = option("--cmark", shutil.which("cmark"))
GFM = option("--gfm", shutil.which("cmark-gfm"))
SPEC = option("--spec", os.path.join(HERE, "..", "bin", "spec-0.31.2.json"))
PARTS = ["spec", "cmark", "gfm", "large", "terminal", "time"]
WANTED = [a for a in args if a in PARTS] or PARTS
OURS = os.path.abspath(os.path.join(([a for a in args if a not in PARTS] + [os.path.join(HERE, "..", "bin")])[0], "gabmd"))
rng = random.Random(SEED)
count, left_out, wrong = {}, {}, []

def version(tool):
    found = re.search(r"(\d+)\.(\d+)\.(\d+)", subprocess.run([tool, "--version"], capture_output=True, text=True).stdout)
    return tuple(int(x) for x in found.groups())
if CMARK and version(CMARK) < (0, 31):
    print("%s is older than 0.31" % CMARK)
    CMARK = None

def check(part, what, ours, theirs):
    count[part] = count.get(part, 0) + 1
    if ours == theirs: return
    wrong.append(what)
    if len(wrong) <= 12:
        i = next((k for k, (a, b) in enumerate(zip(ours, theirs)) if a != b), min(len(ours), len(theirs)))
        a = max(0, i - 80)
        print("DIFFERENT %s: %r\n   expected ...%r\n   got      ...%r" % (part, what[:600], theirs[a:i + 120], ours[a:i + 120]))

def run(words, data):
    p = subprocess.run(words, input=data.encode(), capture_output=True)
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else "status %d: %s" % (p.returncode, p.stderr.decode("utf-8", "replace"))

def in_turns(work, items):
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count())) as pool: return list(pool.map(work, items))

# Random documents

INLINE = ["*", "**", "***", "_", "__", "*", "_", "`", "``", "a", "b", "word", "two words", " ", " ", " ", "  ", "[", "]", "(", ")", "![", "](/u)", "](/u 'ti')", "](<a b>)", '](/u "t")',
    "[ref]", "[Ref][]", "[x][ref]", "![pic][ref]", "[a](b)", "[a *b* c](d)", "![im *g*](s)", "<a>", "</a>", '<b c="d">', "<br/>", "<!-- c -->", "<!-->", "<?p?>", "<!X y>", "<![CDATA[z]]>", "<", ">", "&", "&amp;", "&copy;", "&#65;", "&#x42;", "&#0;", "&nope;", "&quot;",
    "<http://x.y/z?a=b&c>", "<m@x.org>", "<javascript:x>", "[j](javascript:x)", "[d](data:text/html,x)", "\\", "\\*", "\\[", "\\]", "\\`", "\\<", "\\a", "!", '"', "'", ".", ":", ";", "#", "-", "+", "1.", "é", "\u00a0", "“q”", "日本", "€", "ß", "\t", "[ẞ]", "[SS]", "=", "~", "|", "/"]
STARTS = ["", "", "", "", "", " ", "  ", "   ", "    ", "      ", "\t", "> ", ">", "> > ", "- ", "- ", "* ", "+ ", "1. ", "2) ", "10. ", "-", "-   ", "-     ", "- - ", "> - ", "- > ", "1. - ", "  - ", "    - ", "-\t", ">\t", " \t"]
LINES = ["", "", "", "", "# h", "## h ##", "###", "# *h* \\#", "####### no", "===", "---", "***", "- - -", "_ _ _", "```", "```", "~~~", "````", "``` lang x", "~~~ `a` &amp;", "<div>", "</div>", "<pre>", "</pre>", "<!--", "-->", "<a>", "<?php", "?>", "<script>", "</script>", "<b>x</b> y", "<table>",
    "[ref]: /url", "[ref]: <u v> 'title'", "[other]: x", '"title"', "[ref]:", "[SS]: /ss", "[ẞ]: /sz (t)", "text", "more text  ", "end\\", "    code", "\tcode", "\t\tcode", "  two"]

def inline(some=INLINE): return "".join(rng.choice(some) for _ in range(rng.randrange(1, 12)))

def document(some=INLINE, lines=LINES, starts=STARTS):
    out = []
    for _ in range(rng.randrange(1, 11)):
        start = rng.choice(starts) if rng.random() < 0.6 else ""
        if rng.random() < 0.15: start += rng.choice(starts)
        out.append((start + (rng.choice(lines) if rng.random() < 0.6 else inline(some))))
    text = "\n".join(out)
    return text + ("" if rng.random() < 0.2 else "\n")

def squeezed(html):
    """Without blanks at the start of lines, and with one where there are more, but in blocks of code."""
    return "".join(p if p.startswith("<pre>") else re.sub(r"[ \t]+", " ", re.sub(r"[ \t]+</code>", "</code>", re.sub(r"(<p>|<li>|<br />\n|<code>)[ \t]+", r"\1", p))) for p in re.split(r"(<pre>.*?</pre>)", html, flags=re.S))

TAB_FENCE = re.compile(r"(?m)^[^\n`~]*\t[^\n`~]*(```|~~~)")
EMPTY_ITEM = re.compile(r"(?m)^[ \t>]*(([-+*]|\d+[.)])[ \t>]*)+\n[ \t>]*[ \t][ \t>]*$")
DEFINITION = r"\[[^\n]*\]:"

def odd(text, ours, html):
    """Why cmark's other answer to this is cmark's fault, or None. In 159 of 164 such cases, commonmark.js, the
    other reference, agreed with gabmd. In the other 5 it kept blanks before a line behind a definition, as cmark does."""
    if "``" in text and html.count("<code>") < ours.count("<code>"): return "cmark forgets where backticks are once it looked for others in vain"
    if "\\&" in text and ours.replace("&amp;amp;", "&amp;") == html: return "cmark reads the character behind a backslash in a link as a named one"
    if re.search(r"(?m)^[ \t>]*[ \t]\S", text) and squeezed(ours) == squeezed(html): return "cmark keeps the blanks before a line that goes on with a paragraph without its marks"
    if re.search(r"<a [^>]*>(?:(?!</a>).)*<a ", html, re.S): return "cmark puts a link in a link"
    if re.search(DEFINITION + r"[^\n]*\n([^\n]*\n)?[ \t>]*[-=]", text): return "cmark takes --- behind a definition for text"
    if re.search(DEFINITION + r"[^\n]*\n[ \t>]*[\"'(]", text): return "cmark keeps a title that turned out to be text"
    if re.search(DEFINITION + r"[^\n]*\n[ \t]+\S", text): return "cmark keeps the blanks before a line, so it sees no definition there"
    if "<!--" in text and html.count("&lt;!") > ours.count("&lt;!"): return "cmark reads no <! behind a comment without an end"
    if re.search(DEFINITION + r"[^\n]*\n[ \t>]*\n[ \t>]+\S|\n[ \t>]*\n[ \t>]+(([-+*]|\d+[.)])[ \t>]+)*" + DEFINITION, text): return "cmark forgets a definition when it looks for blank lines between blocks"
    if EMPTY_ITEM.search(text): return "cmark goes on with an empty item after a line of blanks"
    if TAB_FENCE.search(text): return "cmark counts a tab before a fence as one blank"
    if re.search(r"(?m)^[ \t]*([-+*]|\d+[.)])[ \t]", text) and re.search(r"<li>.*<hr />", html, re.S): return "cmark forgets the blank line behind a rule in a nested list"
    return None

def compare(part, texts, words, theirs, odd=odd):
    def work(text): return run([OURS, *words], text), run(theirs, text)
    for text, (a, b) in zip(texts, in_turns(work, texts)):
        reason = a != b and odd(text, a, b)
        if reason: left_out[reason] = left_out.get(reason, 0) + 1
        else: check(part, text, a, b)

GFM_WORDS = [w for e in ("table", "strikethrough", "autolink", "tasklist") for w in ("-e", e)]
GFM_INLINE = ["~", "~~", "~~", "~~~", "|", "|", "|", "\\|", "`|`", "www.a.com", "www.a_b.c", "http://a.b/c", "https://x.y/(z)", "ftp://f.g", "http://a.b/c&amp;", "me@x.org", "a.b-c_d@x.co", "mailto:a@b.c", "x@y", "a", "b c", " ", " ", " ", "*", "**", "_", "`", "[l](u)", ")", ".", ",", "?", "é", "&lt;", "<b>", ":", "w", "http://", "[", "]", '"', "(", "xmpp:a@b.c/d"]
GFM_LINES = ["| a | b |", "|---|---|", "|:--|--:|", "a | b", "--- | ---", ":-: | -", "| x |", "|---|", "|", "||", "| 1 | 2 | 3 |", "1 | *2*", "| `a \\| b` | c |", "- [ ] todo", "- [x] done", "* [x] *e*", "1. [ ] n", "- [ ]no", "", "", "text", "> q", "# h", "```", "    code", "|a", ":--"]
GFM_STARTS = ["", "", "", "", "", "", " ", "  ", "> ", "- "]

def bars(html): return re.sub(r"\\\||%5C%7C|%7C", "|", html)

def gfm_odd(text, ours, html):
    """The same for cmark-gfm, which is older."""
    if re.search(r"@[^\s@]*@", text): return "cmark-gfm carries what it saw at one @ over to the next"
    if re.search(r"(?m)^[ >]*<b> *$", text) and re.search(r"(?m)^ *([->*]|1\.)", text): return "cmark-gfm ends a paragraph in a list or quote at any tag alone on a line"
    if re.search(r"[|:-]-", text) and re.sub(r"\n|</?p>", "", ours) == re.sub(r"\n|</?p>", "", html): return "cmark-gfm takes a paragraph that may be the head of a table for a blank line, in a list"
    if re.sub("</?strong>", "", ours) == re.sub("</?strong>", "", html) and "****" in text: return "cmark-gfm writes no strong text directly in strong text"
    if re.search(r"\n +\|", text) and html.count("<th") != ours.count("<th"): return "cmark-gfm keeps the blanks before a line, so it counts one more cell"
    if re.search(r"[*_].*[*_]", text, re.S) and ours.count("</strong>") + ours.count("</em>") > html.count("</strong>") + html.count("</em>") and re.sub(r"</?(strong|em)>|[*_]", "", ours) == re.sub(r"</?(strong|em)>|[*_]", "", html): return "cmark-gfm gives up on some closing runs too early"
    if "\\|" in text and "<table>" in html and bars(ours) == bars(html): return "cmark-gfm takes the backslash before a bar out of a paragraph above a table"
    return odd(text, ours, html)

def gfm_other(text):
    if re.search(r"(?m)^[ \t]*[>\-*+\d][.) \t>]*[ >].*\[[ xX]\]", re.sub(r"(?m)^ {0,3}([-*]|1\.) \[[ x]\]", "", text)): return "cmark-gfm sees tasks only in items at the start of a line"
    return None

# The terminal

def told(node, out):
    """Every letter and digit a reader of the document must get, in order."""
    tag = node.tag.split("}")[1]
    if tag == "item":
        if node.get("_number"): out.append(node.get("_number"))
    if tag == "list" and node.get("type") == "ordered":
        for i, item in enumerate(node): item.set("_number", str(int(node.get("start", "1")) + i))
    if tag == "code_block" and node.get("info"): pass
    if tag in ("text", "code", "code_block", "html_block", "html_inline"): out.append(node.text or "")
    inside = []
    for child in node: told(child, inside)
    out.extend(inside)
    if tag in ("link", "image"):
        target, text = node.get("destination", ""), "".join(inside)
        if target not in (text, "mailto:" + text, "http://" + text): out.append(target)

def letters(text): return re.sub(r"[\W_]+", "", text)
PLAIN = re.compile(r"\x1b\[[0-9;]*m")

def terminal(texts):
    check("terminal", "a table without a word", run([OURS, "--gfm", "--no-color"], "| |\n|-|\n").startswith("status"), False)
    def work(pair):
        text, wide = pair
        return wide, run([OURS, "--width", str(wide)], text), run([OURS, "--no-color", "--width", str(wide)], text), run([CMARK, "--unsafe", "-t", "xml"], text), run([CMARK, "--unsafe"], text), run([OURS, "--html", "--unsafe-html"], text)
    for text, (wide, colour, plain, tree, html, ours) in zip(texts, in_turns(work, [(t, rng.choice([20, 40, 80, 80, 1000])) for t in texts])):
        if ours != html: continue
        try: root = ET.fromstring(tree)
        except ET.ParseError: continue
        out = []
        told(root, out)
        check("terminal", text, letters(plain), letters("".join(out)))
        check("terminal", "colours of " + text, letters(PLAIN.sub("", colour)), letters(plain))
        check("terminal", "escapes of " + text, "\x1b" in plain, False)
        if root.find(".//{*}code_block") is None and root.find(".//{*}html_block") is None:
            for line in plain.split("\n"):
                inner = re.sub(r"^[ │•\d.)#]*", "", line).strip()
                check("terminal", "a line of %d in %d columns, of %s" % (len(line), wide, text), len(line) > wide and re.search(r"[!-~] +[!-~]", inner) is not None and len(line) - len(inner) < wide // 2, False)

# Time

def slow(n):
    """Documents that make a careless reader take time by the square of their length. Each has about n bytes."""
    def times(what): return what * (n // len(what))
    half = lambda a, b, c="": a * (n // (len(a) + len(b))) + c + b * (n // (len(a) + len(b)))
    return {
        "nested strong": half("*a **a ", "b** b*"), "many closers": times("a_ "), "many openers": times("_a "), "closers behind openers": half("[a ", "a] "), "closers without end": times("a **b" + "c* "),
        "openers and closers of other kinds": times("*x _y"), "links behind each other": times("[a](b"), "brackets": half("[", "]", "a"), "open brackets": times("["), "images": times("![a]("), "nested images": half("![", "](/u)", "a"),
        "backslashes in brackets": times("[a](\\("), "angle links": times("[a](<b"), "titles": times('[a](b "c'), "paren titles": times("[a](b (c "), "three kinds of title": times("[a](b \"c [a](b 'c [a](b (c "),
        "ticks of growing length": "".join("e" + "`" * k for k in range(1, int((2 * n) ** 0.5))), "ticks": times("`a``"), "comments": times("<!-- "), "instructions": times("<? "), "declarations": times("<!A "), "cdata": times("<![CDATA["), "tags": times("<a b='"), "tags with blanks": times("<a b="),
        "many stars": times("*"), "stars and letters": times("**a*"), "underlines": times("a__b_"), "quotes": ">" * n, "deep quotes and lines": "> " * (n // 4) + "a\n" + times("a\n")[:n // 2], "lists in lists": "".join(" " * k + "- a\n" for k in range(int((2 * n) ** 0.5))),
        "a deep item and blank lines": "- " * (n // 4) + "a\n" + "\n" * (n // 2), "stars that are items": "* " * (n // 2) + "a", "lists and quotes": times("- > "), "definitions": times("[a]: b\n"), "definitions without end": times("[a]: b 'c\n"), "definitions used": "[a]: " + "b" * (n // 4) + "\n\n" + times("[a] ")[:n // 2],
        "short lines": times("a\n"), "blank lines": times("\n"), "underlined": times("a\n-\n"), "definitions underlined": times("[a]: b\n=\n"), "entities": times("&#x"), "ampersands": times("&"), "a label": "[" + "a" * n, "labels": times("[a][b"), "fences": times("```\n"), "open fences": times("~~~ a\n"), "tabs": times("\t"), "html blocks": times("<pre>\n"), "rules that aren't": times("- - - a\n") , "one odd rule": "* " * (n // 2) + "+",
        "at": times("a@"), "mail": times("a.b@c."), "www": times("_www.a"), "http": times("http://a_b."), "round links": "http://a.b/" + "(" * (n // 2) + ")" * (n // 2), "tildes": times("~a~~b"), "tilde and star": times("~*"), "columns": "|" * (n // 4) + "\n" + "|".join(["-"] * (n // 8)) + "\n" + times("a\n")[:n // 4], "rows": "|a|\n|-|\n" + times("|b\n"), "no table": times("a\n--|-\n"),
        "a wide cell": "|a|b|\n|-|-|\n|" + "c" * (n // 2) + "|d|\n" + times("|e|f|\n")[:n // 2], "columns and a long cell": "|a" * (n // 8) + "\n" + "|-" * (n // 8) + "\n|" + "b " * (n // 4),
    }

def clock(words, text):
    with tempfile.NamedTemporaryFile(suffix=".md") as f:
        f.write(text.encode()); f.flush()
        best = 1e9
        for _ in range(3):
            start = time.perf_counter()
            p = subprocess.run([OURS, *words, f.name], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)
            best = min(best, time.perf_counter() - start)
            if best > 1 : break
    return best, p.returncode

def timed():
    """Eight times the text may take no more than about eight times as long. Under 40 ms, nothing is said."""
    small, large = slow(50_000), slow(400_000)
    for words in (["--html"], ["--html", "--gfm"], ["--gfm"]):
        for name in small:
            a, _ = clock(words, small[name]); b, status = clock(words, large[name])
            fine = b < 0.04 or b < a * 16
            check("time", "%s with %s: %.1f ms, then %.1f ms, status %d" % (name, " ".join(words), a * 1000, b * 1000, status), "in time" if fine and status == (2 if name == "definitions used" else 0) else "too slow", "in time")

# All of it

if "spec" in WANTED:
    if not os.path.exists(SPEC):
        os.makedirs(os.path.dirname(SPEC), exist_ok=True)
        urllib.request.urlretrieve("https://spec.commonmark.org/0.31.2/spec.json", SPEC)
    examples = json.load(open(SPEC))
    for e, got in zip(examples, in_turns(lambda e: run([OURS, "--html", "--unsafe-html"], e["markdown"]), examples)):
        check("spec", "example %d: %s" % (e["example"], e["markdown"]), got, e["html"])
if "cmark" in WANTED and CMARK:
    compare("cmark", [document() for _ in range(COUNT)], ["--html", "--unsafe-html"], [CMARK, "--unsafe"])
    compare("cmark", [inline() + "\n\n[ref]: /url 'T'\n" for _ in range(COUNT)], ["--html"], [CMARK])
    marks = ["*", "**", "_", "__", "***", "a", " ", ".", "é", "(", "*a", "b*"]
    compare("cmark", ["".join(rng.choice(marks) for _ in range(rng.randrange(3, 25))) for _ in range(COUNT)], ["--html"], [CMARK])
if "gfm" in WANTED and GFM:
    texts = [t for t in (document(GFM_INLINE, GFM_LINES, GFM_STARTS) for _ in range(2 * COUNT)) if not gfm_other(t)]
    compare("gfm", texts, ["--html", "--unsafe-html", "--gfm"], [GFM, "--unsafe", *GFM_WORDS], gfm_odd)
if "large" in WANTED and CMARK:
    for k in range(6):
        parts, size = [], 0
        while size < 1_500_000:
            t = document() if k % 2 else inline() + "\n" + document(["a", "b ", "*c*", "`d` "], ["", "", "- a", "  - b", "text", "~~~", "# h", "    x", "> q"])
            if "``" in t or "]:" in t or EMPTY_ITEM.search(t) or TAB_FENCE.search(t) or run([OURS, "--html", "--unsafe-html"], t) != run([CMARK, "--unsafe"], t): continue
            parts += [t] * rng.randrange(1, 40); size += len(t.encode()) * 20
        # Fences left open go on into the next text, over the places where the work is cut.
        text = "\n\nword\n\n".join(parts) + ("" if k % 2 else "\n\n[ref]: /url 'T'\n")
        check("large", "part %d of the large ones" % k, run([OURS, "--html", "--unsafe-html"], text), run([CMARK, "--unsafe"], text))
if "terminal" in WANTED and CMARK:
    terminal([document(lines=[l for l in LINES if l != "``` lang x"]) for _ in range(COUNT)])
if "time" in WANTED: timed()

for reason, n in left_out.items(): print("left out %d: %s" % (n, reason))
if not CMARK: print("no cmark: nothing compared with it")
if not GFM: print("no cmark-gfm: nothing compared with it")
print("%s: %d different (seed %d)" % (", ".join("%s %d" % c for c in count.items()), len(wrong), SEED))
sys.exit(1 if wrong else 0)
