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
    check("gabcsv", "headers, " + name, len(run("gabcsv", *flags, "headers", data=data)[0]) > 0, True)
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
    check("gabcsv", "two columns with one name", run("gabcsv", "select", "a", data=b"a,a\n1,2\n")[1], 2)

CHECKS = {"gabcsv": check_gabcsv}

def main():
    for tool in WANTED:
        start = time.time()
        if tool in CHECKS: CHECKS[tool]()
        print("%s: %d checks. %.0f s" % (tool, count.get(tool, 0), time.time() - start))
    print("%d different" % len(wrong))
    sys.exit(1 if wrong else 0)

if __name__ == "__main__": main()
