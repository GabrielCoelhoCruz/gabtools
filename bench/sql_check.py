#!/usr/bin/env python3
"""Checks gabsql against SQLite itself.

Usage: sql_check.py [FOLDER WITH THE TOOLS] [--seed N] [--rounds N] [--keep] [PART]...

Parts: written (queries written by hand), queries (random tables, data and queries beside Python's sqlite3 module), large (the same on a file that is read
on all cores), output (list, CSV and JSON beside the sqlite3 program), refused (what must stop before any output),
broken (damaged files must end with an error, never a crash or a hang), logs (write-ahead logs and rollback journals),
moving (another program changes the file meanwhile).

Rows count in their order only where ORDER BY settles it. A sum of floats may differ in its last digits where a query
joins tables or an index offers several ways to go, because SQL fixes no order there. So may a text that NOCASE takes for
equal. Those are counted apart.
"""
import json, math, os, random, re, shutil, sqlite3, struct, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def option(name, default):
    if name not in args: return default
    i = args.index(name); value = int(args[i + 1]); del args[i:i + 2]
    return value
SEED = option("--seed", 1)
ROUNDS = option("--rounds", 12)
KEEP = "--keep" in args
if KEEP: args.remove("--keep")
PARTS = ["written", "schemas", "queries", "large", "output", "refused", "broken", "logs", "moving"]
BIN = args[0] if args and args[0] not in PARTS else os.path.join(HERE, "..", "bin")
WANTED = [a for a in args if a in PARTS] or PARTS
TOOL = os.path.join(os.path.abspath(BIN), "gabsql")
PROGRAM = shutil.which("sqlite3")
rng = random.Random(SEED)
count, wrong, near, versions = {}, [], 0, 0
part = ""
FOLDER = tempfile.mkdtemp(prefix="gabsql-check-")

plain = sqlite3.connect(":memory:")
# Some builds of SQLite let no blob match LIKE or GLOB, and older versions make NULL of a part of an empty blob.
BLOBS_MATCH = plain.execute("select x'61' like 'a'").fetchone()[0]
OLD = sqlite3.sqlite_version_info < (3, 50)
# Up to 3.54, NOT IN overlooks a NULL that it finds through an index in descending order. A + keeps it from the index.
NO_INDEX = "+" if sqlite3.sqlite_version_info < (3, 55) else ""
DIGITS = "17" if len(plain.execute("select cast(1.0/3 as text)").fetchone()[0]) > 17 else "15"

def fault(what, *lines):
    wrong.append(what)
    if len(wrong) <= 12: print("DIFFERENT %s: %s" % (part, what), *("   " + str(x)[:700] for x in lines), sep="\n")

def check(what, ours, theirs):
    count[part] = count.get(part, 0) + 1
    if ours == theirs: return True
    fault(what, "expected %r" % (theirs,), "got      %r" % (ours,))
    return False

def run(*words, data=b"", limit=60):
    try: p = subprocess.run([TOOL, "--digits", DIGITS, *words], input=data, capture_output=True, timeout=limit)
    except subprocess.TimeoutExpired: return b"", -99, "no end after %d s" % limit
    return p.stdout, p.returncode, p.stderr.decode("utf-8", "replace")

def path(name): return os.path.join(FOLDER, name)

def connect(name):
    con = sqlite3.connect(name, isolation_level=None)
    con.text_factory = lambda b: b.decode("utf-8", "surrogateescape")
    return con

# What JSON makes of a value

def as_json(v):
    if isinstance(v, bytes): return v.decode("latin-1")
    # The sqlite3 program prints a negative zero as 0.0, and so do we.
    if v == 0.0 and isinstance(v, float): return 0.0
    return v

def key(row): return [(0, 0) if v is None else (1, float("%.12g" % v), type(v).__name__, repr(v) if isinstance(v, int) else "%.12g" % v) if isinstance(v, (int, float)) else (2, v.lower(), v) for v in row]

def same(a, b, loose):
    # 0 and 0.0 are equal, and which one min or max shows depends on the order of the rows.
    if type(a) is not type(b): return loose and None not in (a, b) and a == b
    if isinstance(a, float):
        if a == b: return True
        # What was printed with 15 digits reads as another number.
        if DIGITS == "15" and abs(a - b) <= 1e-14 * abs(a): return True
        return loose and abs(a - b) <= 1e-9 * max(abs(a), abs(b), 1.0)
    # Which of two texts that NOCASE takes for equal is the least depends on the order, too.
    return a == b or (loose and isinstance(a, str) and a.lower() == b.lower())

def program_agrees(name, sql, ordered):
    """Whether the sqlite3 program, which may be of another version than Python's, says what we say."""
    if not PROGRAM: return False
    p = subprocess.run([PROGRAM, "-readonly", name, sql], capture_output=True)
    three = subprocess.run([PROGRAM, ":memory:", "select 1.0/3"], capture_output=True).stdout
    q = subprocess.run([TOOL, "--digits", "17" if len(three) > 18 else "15", name, sql], capture_output=True)
    a, b = p.stdout.split(b"\n"), q.stdout.split(b"\n")
    return p.returncode == 0 and (a == b if ordered else sorted(a) == sorted(b))

def compare(con, name, sql, ordered=False, loose=False):
    """One query on both sides."""
    global versions
    text = compare_once(con, name, sql, ordered, loose)
    if not text: return
    # Which of equal values comes first can hang on the index that SQLite takes.
    plain = re.sub(r"\b((?:from|join) t\d \w+)", r"\1 not indexed", sql)
    if program_agrees(name, sql, ordered) or plain != sql and not compare_once(con, name, sql, ordered, loose, plain): versions += 1
    else: fault(*text)

def compare_once(con, name, sql, ordered, loose, theirs_sql=None):
    global near
    try: theirs, bad = [tuple(as_json(v) for v in r) for r in con.execute(theirs_sql or sql)], None
    except sqlite3.Error as e: theirs, bad = None, str(e)
    out, status, err = run("--json", name, sql)
    count[part] = count.get(part, 0) + 1
    if bad == "integer overflow" and status == 0 and loose:
        # On the way through an index a sum can go beyond 64 bits and come back.
        near += 1
        return
    if bad:
        return None if status == 2 else (sql, "sqlite3 fails with: " + bad, "status %d, %r" % (status, out[:300]))
    if status != 0: return sql, "status %d: %s" % (status, err), "expected %d rows: %r" % (len(theirs), theirs[:4])
    try: ours = [tuple(v for _, v in r) for r in json.loads(out.decode("utf-8", "surrogateescape"), object_pairs_hook=list)] if out else []
    except ValueError as e: return sql, "no JSON: %s" % e, out[:300]
    if not ordered: ours, theirs = sorted(ours, key=key), sorted(theirs, key=key)
    if len(ours) == len(theirs):
        off = [(a, b) for a, b in zip(ours, theirs) if len(a) != len(b) or not all(same(x, y, False) for x, y in zip(a, b))]
        if not off: return
        if loose and all(len(a) == len(b) and all(same(x, y, True) for x, y in zip(a, b)) for a, b in off):
            near += 1
            return
        return sql, "%d of %d rows differ, first:" % (len(off), len(ours)), "expected %r" % (off[0][1],), "got      %r" % (off[0][0],)
    return sql, "expected %d rows, got %d" % (len(theirs), len(ours)), "expected %r" % theirs[:5], "got      %r" % ours[:5]

# Random tables

WORDS = ["", "a", "A", "b", "B", "abc", "ABC", "Abd", "aé", "é", "ß", "10", "9", "1.5", " 7", "7 ", "1e3", "-3", "0x10", "x_y", "50%", "zebra", "Zoë", "日本", "abcabc", "12abc", "a b", "  pad  ", "2024-02-29", "1999-12-31 23:59:59", ".5", "5.", "+4", "9223372036854775808"]
INTS = [0, 1, 2, 3, -1, 7, 10, 100, 127, 128, -128, -129, 32767, 32768, 8388607, -8388609, 2147483647, 2147483648, 140737488355327, 140737488355328, 9007199254740993, 9223372036854775807, -9223372036854775808]
REALS = [0.0, 0.5, 1.0, 1.5, -2.25, 0.1, 0.2, 0.30000000000000004, 1e10, 1e15, 1e17, 1e-7, 123456.789, 1e100, -1e-300, 9007199254740992.0, 9.3e18, 2.675, 1.005]
TYPES = ["INTEGER", "INT", "TEXT", "VARCHAR(20)", "REAL", "DOUBLE", "NUMERIC", "BLOB", "", "TEXT COLLATE NOCASE", "BOOLEAN", "DECIMAL(8,2)", "CLOB", "DATE"]

def halfway(x):
    """Whether the digits behind the first 15 are so close to a half that SQLite before 3.50 rounds some of them wrongly."""
    d = ("%.24e" % abs(x)).replace(".", "") if x is not None and math.isfinite(x) else "0" * 30
    return abs(int(d[15:22]) - 5000000) < 5000

def real_number():
    x = rng.uniform(-1e3, 1e3)
    return round(x, 3) if OLD and halfway(x) else x

def value(kind, small):
    x = rng.random()
    if x < 0.1: return None
    if x < 0.2: kind = rng.choice(["INT", "REAL", "TEXT", "BLOB"])
    if "INT" in kind or "BOOL" in kind: return rng.randrange(6) if small else rng.choice(INTS) if rng.random() < 0.3 else rng.randrange(-1000, 1000)
    if "REAL" in kind or "DOUB" in kind or "DEC" in kind or "NUM" in kind: return rng.choice(REALS) if rng.random() < 0.3 else round(rng.uniform(-100, 100), rng.randrange(4)) if rng.random() < 0.5 else real_number()
    # What a zero byte behind a number does has changed since 3.46.
    if "BLOB" in kind and rng.random() < 0.7: return rng.choice([b"0" if OLD else b"", b"abc", b"\x01" if OLD else b"\x00\x01", b"12", b"12" if OLD else b"5\x00", b"12" if OLD else b"1.5\x006", bytes(rng.randrange(256) for _ in range(rng.randrange(12)))])
    w = rng.choice(WORDS)
    if rng.random() < 0.05: w = w * rng.randrange(2, 3000)
    elif rng.random() < 0.3: w += str(rng.randrange(20))
    return w

class Table:
    def __init__(self, con, name, rows):
        self.name, self.columns = name, []
        n = rng.randrange(2, 7)
        kinds = [rng.choice(TYPES) for _ in range(n)]
        names = ["c%d" % i for i in range(n)]
        if rng.random() < 0.2: names[-1] = "Odd name"
        self.quoted = ['"%s"' % c if " " in c else c for c in names]
        how = rng.choice(["rowid", "ipk", "ipk", "without", "unique"])
        parts = ["%s %s" % x for x in zip(self.quoted, kinds)]
        self.rowid = how != "without"
        if how == "ipk": kinds[0] = "INTEGER"; parts[0] = "%s INTEGER PRIMARY KEY" % self.quoted[0]
        if how == "without":
            two = rng.random() < 0.5
            parts.append("PRIMARY KEY (%s%s)" % (self.quoted[1], (", " + self.quoted[0] + rng.choice(["", " DESC"])) if two else ""))
        if how == "unique": parts[1] += " UNIQUE"
        con.execute("create table %s (%s)%s" % (name, ", ".join(parts), " without rowid" if how == "without" else ""))
        small = [rng.random() < 0.5 for _ in range(n)]
        def fill(columns):
            marks = ",".join("?" * len(columns))
            con.executemany("insert or ignore into %s(%s) values (%s)" % (name, ",".join(self.quoted[i] for i in columns), marks),
                ([(None if rng.random() < 0.9 else rng.randrange(-50, 5000)) if how == "ipk" and i == 0 else value(kinds[i], small[i] and i) for i in columns] for _ in range(rows)))
        con.execute("begin")
        fill(range(n))
        if rng.random() < 0.4: con.execute("delete from %s where hex(%s) glob '*[14579B]'" % (name, self.quoted[-1]))
        if rng.random() < 0.3:
            con.execute("alter table %s add column late %s" % (name, rng.choice(["INT DEFAULT 5", "TEXT DEFAULT 'none'", "REAL DEFAULT 1", "", "TEXT DEFAULT NULL", "INT DEFAULT -3"])))
            self.quoted.append("late"); kinds.append("INT"); small.append(True)
            rows //= 4
            fill(range(n + 1))
        con.execute("commit")
        self.kinds = kinds
        self.indexed = how != "rowid"
        for i in range(rng.randrange(3)):
            some = rng.sample(self.quoted, rng.randrange(1, min(3, len(self.quoted)) + 1))
            con.execute("create index %s_i%d on %s (%s)" % (name, i, name, ", ".join(c + rng.choice(["", "", " DESC", " COLLATE NOCASE"]) for c in some)))
            self.indexed = True

def literal(kind="any"):
    k = rng.choice(["INT", "INT", "REAL", "TEXT", "BLOB"]) if kind == "any" or rng.random() < 0.15 else kind
    v = value(k, rng.random() < 0.6)
    if v is None: return "NULL"
    if isinstance(v, bytes): return "x'%s'" % v.hex()
    if isinstance(v, str): return "'%s'" % v[:40].replace("'", "''")
    if v == -9223372036854775808: return "-9223372036854775807"
    return repr(v)

def column(ts):
    t, alias = rng.choice(ts)
    i = rng.randrange(len(t.quoted))
    return "%s.%s" % (alias, t.quoted[i]), t.kinds[i]

def scalar(ts, deep=2):
    x = rng.random()
    if deep == 0 or x < 0.45: return column(ts)[0]
    if x < 0.55: return literal()
    a, b = scalar(ts, deep - 1), scalar(ts, deep - 1)
    if x < 0.7: return "(%s %s %s)" % (a, rng.choice(["+", "-", "*", "/", "%", "||", "&", "|", "<<", ">>"]), b)
    if x < 0.9:
        f = rng.choice(["abs(round(%s, 2))", "length(%s)", "upper(%s)", "lower(%s)", "typeof(%s)", "hex(%s)", "trim(%s)", "ltrim(%s, 'a')", "rtrim(%s)", "round(%s)", "round(%s, 1)", "coalesce(%s, {b})",
            "ifnull(%s, {b})", "nullif(%s, {b})", "iif(%s, {b}, 'no')", "min(%s, {b})", "max(%s, {b})", "substr(%s, 2)", "substr(%s, -3, 2)", "substr(%s, 2, -1)", "replace(%s, 'a', 'xy')", "instr(%s, 'b')", "unicode(%s)", "sign(%s)",
            "cast(%s as text)", "cast(%s as integer)", "cast(%s as real)", "cast(%s as numeric)", "cast(%s as blob)", "(-%s)", "(~%s)", "(not %s)", "+%s", "octet_length(%s)", "concat(%s, '-', {b})", "concat_ws(',', %s, {b})" if not OLD else "+%s",
            "date(%s)", "datetime(%s, 'unixepoch')", "date(%s, '+1 month', 'start of month', '-1 day')", "strftime('%%Y-%%m %%H:%%M:%%S %%j %%w %%s', %s)", "julianday(%s)", "time(%s, '+90 minutes')", "datetime(%s, 'weekday 1')", "unixepoch(%s)"])
        # Before 3.50 or so, days are miscounted and years cut short before the year 0, which is where small numbers are.
        if OLD: f = f.replace("%%j ", "").replace("%%Y-%%m ", "%%m ").replace("'weekday 1'", "'+8 days'").replace("'+1 month', 'start of month', '-1 day'", "'-1 day'")
        if OLD and "substr" in f: f = f.replace("%s", "cast(%s as text)")
        return f.replace("{b}", b.replace("%", "%%")) % a
    if x < 0.96: return "case when %s then %s else %s end" % (test(ts, 0), a, b)
    return "case %s when %s then %s when %s then 'two' end" % (a, literal(), b, literal())

def test(ts, deep=2):
    x = rng.random()
    if deep and x < 0.35: return "(%s %s %s)" % (test(ts, deep - 1), rng.choice(["and", "and", "or"]), test(ts, deep - 1))
    c, kind = column(ts)
    if x < 0.7: return "%s %s %s" % (c, rng.choice(["=", "=", "<", "<=", ">", ">=", "<>", "is", "is not", "=="]), literal(kind) if rng.random() < 0.85 else column(ts)[0])
    if x < 0.76: return "%s %sbetween %s and %s" % (c, rng.choice(["", "not "]), literal(kind), literal(kind))
    if x > 0.82 and x < 0.91 and not BLOBS_MATCH: c = "cast(%s as text)" % c
    if x < 0.82: return "%s %sin (%s)" % (c, rng.choice(["", "not "]), ", ".join(literal(kind) for _ in range(rng.randrange(1, 5))))
    if x < 0.88: return "%s %slike %s" % (c, rng.choice(["", "not "]), rng.choice(["'a%'", "'%B%'", "'_b%'", "'%c'", "'%'", "'1%'", "'aé'", "'x\\_%' escape '\\'", "'%5\\%%' escape '\\'", "'a%c%'"]))
    if x < 0.91: return "%s glob %s" % (c, rng.choice(["'a*'", "'*[a-c]'", "'[^a]*'", "'?'", "'A*c*'", "'*é*'"]))
    if x < 0.95: return "%s %s" % (c, rng.choice(["is null", "not null", "isnull"]))
    if x < 0.97: return "not %s" % c
    return "%s %s %s" % (scalar(ts, 1), rng.choice(["=", "<", ">="]), scalar(ts, 1))

def aggregate(ts, distinct=True):
    c = scalar(ts, 1) if rng.random() < 0.3 else column(ts)[0]
    f = rng.choice(["count(*)", "count(%s)", "sum(%s)", "total(%s)", "avg(%s)", "min(%s)", "max(%s)", "count(distinct %s)", "group_concat(%s)", "group_concat(%s, '; ')", "sum(%s) filter (where %s is not null)"])
    return f.replace("%s", c)

def one_query(con, name, tables):
    kind = rng.choice(["plain", "plain", "where", "where", "order", "order", "group", "group", "whole", "join", "join", "left", "distinct", "union", "from", "in", "scalar", "inside", "inside", "exists", "limit", "grouped order", "with"])
    t = rng.choice(tables)
    ts = [(t, "t")]
    source = "%s t" % t.name
    where = " where " + test(ts) if rng.random() < 0.6 else ""
    some = ", ".join(scalar(ts) for _ in range(rng.randrange(1, 4)))
    loose = t.indexed
    go = lambda sql, ordered=False, loose=loose: compare(con, name, sql, ordered, loose)
    if kind == "plain": go("select %s from %s" % (rng.choice(["*", some, "t.*, 1"]), source) + where)
    elif kind == "where": go("select * from %s where %s" % (source, test(ts)))
    elif kind == "order":
        keys = ", ".join("%s%s%s" % (column(ts)[0], rng.choice(["", "", " collate nocase"]), rng.choice(["", " desc", " asc", " nulls last", " desc nulls first"])) for _ in range(rng.randrange(1, 3)))
        everything = ", ".join("typeof(t.%s), t.%s collate binary" % (c, c) for c in t.quoted)
        go("select * from %s%s order by %s, %s%s" % (source, where, keys, everything, rng.choice(["", " limit 5", " limit 10 offset 3", " limit -1 offset 2"])), True)
    elif kind in ("group", "grouped order"):
        keys = [scalar(ts, 1) if rng.random() < 0.3 else column(ts)[0] for _ in range(rng.randrange(1, 3))]
        aggs = ", ".join(aggregate(ts) for _ in range(rng.randrange(1, 4)))
        # Without WHERE and index there is only one order to go through a table.
        certain = not t.indexed
        having = " having %s" % rng.choice(["count(*) > 1", "max(%s) is not null" % column(ts)[0], "count(*) between 1 and 3"]) if rng.random() < 0.3 else ""
        if not certain and "group_concat" in aggs: aggs = "count(*), sum(%s)" % column(ts)[0]
        shown = ", ".join("typeof(%s)" % k if t.indexed else k for k in keys) if t.indexed else ", ".join(keys)
        go("select %s, %s from %s%s group by %s%s" % (shown if certain else "count(*)", aggs, source, where, ", ".join(keys), having))
    elif kind == "whole":
        aggs = ", ".join(aggregate(ts) for _ in range(rng.randrange(1, 4)))
        if t.indexed and "group_concat" in aggs: aggs = "count(*), total(%s)" % column(ts)[0]
        go("select %s from %s%s" % (aggs, source, where))
    elif kind in ("join", "left"):
        u = rng.choice(tables)
        both = ts + [(u, "u")]
        i, j = rng.randrange(len(t.quoted)), rng.randrange(len(u.quoted))
        on = "t.%s = u.%s" % (t.quoted[i], u.quoted[j])
        if rng.random() < 0.3: on += " and " + test(both, 0)
        where = " where " + test(both, 1) if rng.random() < 0.6 else ""
        what = rng.choice(["count(*), sum(%s)" % column(both)[0], "count(*), min(%s), max(%s)" % (column(both)[0], column(both)[0]), "t.%s, u.%s" % (t.quoted[0], u.quoted[-1])])
        go("select %s from (select * from %s limit 300) t %s %s u on %s%s" % (what, t.name, "left join" if kind == "left" else rng.choice(["join", "inner join"]), u.name, on, where) if rng.random() < 0.2 and t.rowid
           else "select %s from %s t %s %s u on %s%s" % (what, t.name, "left join" if kind == "left" else "join", u.name, on, where), loose=True)
    elif kind == "distinct": go("select distinct typeof(%s), %s from %s%s" % ((column(ts)[0],) * 2 + (source, where)) if rng.random() < 0.5 else "select count(*) from (select distinct %s from %s%s)" % (some, source, where))
    elif kind == "union":
        u = rng.choice(tables)
        a, b = column(ts)[0], column([(u, "u")])[0]
        go("select typeof(%s) x, %s%s union %s select typeof(%s), %s from %s u" % (a, "length(%s) from " % a, source, rng.choice(["", "all"]), b, "length(%s)" % b, u.name))
        go("select count(*) from (select typeof(%s), hex(%s) from %s %s select typeof(%s), hex(%s) from %s u)" % (a, a, source, rng.choice(["union", "union all", "except", "intersect"]), b, b, u.name))
    elif kind == "from":
        a, b = column(ts)[0], column(ts)[0]
        go("select s.a, count(*), max(s.b) from (select %s as a, %s as b from %s%s) s where s.b is not null group by typeof(s.a), s.a collate binary" % (a, b, source, where) if not t.indexed else "select count(s.a), max(s.b) from (select %s as a, %s as b from %s%s) as s where s.b > %s" % (a, b, source, where, literal()))
    elif kind == "in":
        u = rng.choice(tables)
        inner = NO_INDEX + column([(u, "u")])[0]
        # Up to 3.54, this takes a large integer and the real number it is rounded to for equal, which = does not.
        small = "coalesce(typeof(%s) = 'real' or abs(%s + 0.0) < 4e15, 1)" % (inner, inner) if NO_INDEX else "1"
        go("select * from %s where %s %sin (select %s from %s u where %s%s)" % (source, column(ts)[0], rng.choice(["", "not "]), inner, u.name, small, rng.choice(["", " and %s" % test([(u, "u")], 1)])))
    elif kind == "scalar":
        u = rng.choice(tables)
        a, b = column(ts)[0], column([(u, "u")])[0]
        if rng.random() < 0.5: go("select %s, (select max(%s) from %s u) from %s%s" % (a, b, u.name, source, where))
        else: go("select %s, (select count(*) from %s u where %s = %s) from %s%s limit 50" % (a, u.name, a, b, source, where) if not t.indexed else "select sum((select count(*) from %s u where %s = %s)) from (select * from %s limit 40) t" % (u.name, a, b, t.name) if t.rowid else "select 1")
    elif kind == "exists":
        u = rng.choice(tables)
        go("select count(*) from %s where %sexists (select 1 from %s u where %s = %s)" % (source, rng.choice(["", "not "]), u.name, column(ts)[0], column([(u, "u")])[0]))
    elif kind == "inside":
        # Selects that look their rows up for each row around them.
        u = rng.choice(tables)
        a, b, x = column(ts)[0], column([(u, "u")])[0], column([(u, "u")])[0]
        on = "%s = %s" % ((a, b) if rng.random() < 0.5 else (b, a)) + ("" if rng.random() < 0.6 else " and " + test([(u, "u")], 1))
        inner = rng.choice(["select count(*), 1 from %s u where %s" % (u.name, on), "select count(%s), 1 from %s u where %s" % (x, u.name, on), "select min(%s), 1 from %s u where %s" % (x, u.name, on)]).replace(", 1 from", " from")
        if u.rowid and not u.indexed:
            last = " order by u.rowid%s limit 1" % rng.choice(["", " desc"])
            inner = rng.choice([inner, "select %s from %s u where %s%s" % (x, u.name, on, last), "select group_concat(%s) from %s u where %s" % (x, u.name, on), "select %s from %s u where %s limit 1 offset 1" % (x, u.name, on)])
        if t.indexed or not t.rowid: go("select count(*), count(y) from (select (%s) y from %s)" % (inner, source))
        elif rng.random() < 0.7: go("select %s, (%s) from %s%s" % (a, inner, source, rng.choice(["", " limit 9", " limit 200"])))
        else: go("select count(*) from %s where %s in (select %s from %s u where %s)" % (source, column(ts)[0], NO_INDEX + x, u.name, on))
    elif kind == "limit": go("select count(*) from (select * from %s%s limit %d offset %d)" % (source, where, rng.randrange(20), rng.randrange(5)))
    elif kind == "with": go("with w(a, b) as (select %s, %s from %s) select a, b from w where a is not null" % (column(ts)[0], column(ts)[0], source))

def new_file(name, rows, tables=3):
    file = path(name)
    con = connect(file)
    con.execute("pragma page_size = %d" % rng.choice([512, 1024, 4096, 4096, 8192, 65536]))
    con.execute("pragma auto_vacuum = %d" % rng.choice([0, 0, 1, 2]))
    if rng.random() < 0.3: con.execute("pragma journal_mode = wal"); con.execute("pragma wal_autocheckpoint = %d" % rng.choice([0, 5, 1000]))
    return con, file, [Table(con, "t%d" % i, rows if i else rows // 2) for i in range(tables)]

def queries():
    for r in range(ROUNDS):
        con, file, tables = new_file("q%d.db" % r, rng.choice([3, 40, 200, 700]))
        for _ in range(60): one_query(con, file, tables)
        for t in tables: compare(con, file, "select count(*), count(%s) from %s" % (t.quoted[0], t.name))
        con.close()

SHOP = """
create table city (id integer primary key, name text collate nocase, country text, size int);
create table person (id integer primary key, name text not null, city_id int references city(id), born text, pay real, boss int);
create table visit (person_id int, city_id int, day text, cost numeric, primary key (person_id, day)) without rowid;
create table tag (word text primary key, n int, unique (n, word)) ;
create index person_city on person (city_id);
create index person_pay on person (pay desc, name);
create unique index city_name on city (country, name);
insert into city values (1,'Lisbon','PT',500),(2,'porto','PT',230),(3,'Berlin','DE',3600),(4,'berlin','US',10),(5,'Nowhere',null,null);
insert into person values (1,'Ana',1,'1990-02-28',1000.5,null),(2,'Bo',2,'1985-12-31',900,1),(3,'Cy',3,'2000-02-29',null,1),(4,'Di',null,'1999-01-01',900,2),(5,'ed',1,null,1200.25,2),(6,'Flo',9,'1970-01-01',1e3,3),(7,'Ana',3,'2001-07-04',0,3);
insert into visit values (1,2,'2024-01-01',10),(1,3,'2024-01-05','20'),(2,1,'2024-01-01',5.5),(3,1,'2024-02-01',null),(7,5,'2023-12-31','free'),(1,1,'2024-03-01',1);
insert into tag values ('a',1),('b',2),('c',null),('B',2);
create view rich as select id, name, pay * 12 as year from person where pay > 950;
create view named(who, place) as select p.name, c.name from person p left join city c on c.id = p.city_id;
"""

WRITTEN = r"""
select p.name, c.name from person p join city c on c.id = p.city_id order by p.id
select p.name, c.name from person p, city c where c.id = p.city_id and c.country = 'PT' order by 1, 2
select p.name, c.name from person p left join city c on c.id = p.city_id order by p.id
select p.name, c.name from person p left join city c on c.id = p.city_id and c.size > 1000 where p.id < 6 order by p.id
select p.name from person p left join city c on c.id = p.city_id where c.id is null order by p.id
select a.name, b.name, c.name from person a left join person b on b.id = a.boss left join person c on c.id = b.boss order by a.id
select p.name, v.day, c.name from person p join visit v on v.person_id = p.id join city c on c.id = v.city_id order by p.id, v.day
select count(*) from person cross join city
select count(*) from person a join person b on a.id < b.id
select * from person natural join (select id, 'x' as mark from city)
select * from visit join person using (city_id) order by day, person.id, visit.person_id
select city_id, count(*) from visit v left join person using (city_id) group by city_id order by city_id
select name from city where name = 'BERLIN' order by id
select name from city where name = 'BERLIN' collate binary
select name from city where 'LISBON' = name
select distinct name from city order by name
select name, count(*) from city group by name order by 1
select name from city order by name collate binary desc
select max(name), min(name) from city
select country, max(size), name from city group by country order by country
select name from person where pay = '900' order by id
select name from person where pay between 900 and '1000.5' order by pay desc, name
select name, pay from person order by pay desc, name limit 3
select name, pay from person order by pay, name desc limit 3 offset 1
select id from person order by id desc limit 2
select * from visit where person_id = 1 and day > '2024-01-01'
select * from visit where person_id >= 2 order by person_id, day
select typeof(cost), cost from visit order by person_id, day
select sum(cost), avg(cost), total(cost), count(cost), max(cost) from visit
select person_id, group_concat(day, '/') from visit group by person_id
select word from tag where n = 2 order by word
select n, word from tag where n is null
select * from rich order by id
select r.name, r.year from rich r where r.year > 12000 order by r.id
select who, place from named where place like 'l%' order by who
select count(*) from named n join rich r on r.name = n.who
with big as (select * from city where size > 200), top(n, s) as (select name, size from big) select n, s from top order by s
with a as (select 1 as x union all select 2), b as (select x + 1 as y from a) select a.x, b.y from a, b order by 1, 2
select 1 union select 1 union all select 1
select 3 as n union select 1 union select 2 order by n desc
select id from city union all select id from person order by 1 limit 4 offset 2
select city_id from person except select id from city order by 1
select city_id from person intersect select city_id from visit order by 1
select name from city union select name from person order by name collate nocase limit 5
select name, (select count(*) from visit v where v.person_id = p.id) from person p order by p.id
select name, (select day from visit v where v.person_id = p.id order by day desc limit 1) as last from person p order by p.id
select name from person p where exists (select 1 from visit v where v.person_id = p.id and v.cost > 5) order by id
select name from person p where not exists (select * from visit where person_id = p.id) order by id
select name from person where city_id in (select id from city where country = 'PT') order by id
select name from person where city_id not in (select id from city) order by id
select name from person where city_id not in (1, 2, null) order by id
select name from person p where pay > (select avg(pay) from person q where q.city_id = p.city_id) order by id
select name from person p where 1 in (select v.city_id from visit v where v.person_id = p.id) order by id
select (select name from city where id = 99), (select 5 where 0)
select (select max(size) from city) - size from city where size is not null order by id
select x.c, count(*) from (select city_id as c from person where city_id is not null) x group by x.c order by 2 desc, 1
select substr(born, 1, 3) || '0s' as decade, count(*) from person where born is not null group by decade order by decade
select city_id, count(*) as n from person group by 1 having n > 1 order by n desc, 1
select city_id c, sum(pay) from person where c > 1 group by c order by c
select count(*), count(pay), sum(pay), avg(pay), min(pay), max(pay) from person where 0
select city_id, count(*) from person where 0 group by city_id
select sum(id), sum(pay), total(id) from person
select count(distinct pay), sum(distinct pay), group_concat(distinct name) from person
select count(*) filter (where pay > 900), sum(id) filter (where pay is null) from person
select case when pay > 1000 then 'much' when pay is null then 'none' else 'some' end k, count(*) from person group by k order by k
select case city_id when 1 then 'one' when 3 then 'three' end from person order by id
select max(1, 2.5, -3), min('b', 'a'), max(1, null), coalesce(null, null, 3), ifnull(null, 'x'), nullif(1, 1), nullif(1, 2)
select 7 / 2, -7 / 2, 7 % 3, -7 % 3, 7 / 2.0, 1 / 0, 1 % 0, 1.0 / 0, 5 % 2.9
select 9223372036854775807 + 1, -9223372036854775808 - 1, 9223372036854775807 * 2, -9223372036854775808, 0x10, 0xffffffffffffffff
select 1 << 63, 1 << 64, -1 >> 1, 1 << -1, ~5, 6 & 3, 6 | 3, -8 >> 70
select '5' + 3, 'abc' + 1, '3.5abc' * 2, '1e2' + 0, -'4', '' + 0, x'35' + 1
select 1 = 1.0, 1 = '1', '1' = '1.0', null = null, null is null, 1 is not null, 'a' < 'B', 'a' < 'B' collate nocase, x'61' > 'a', 2 > '1'
select 1 and null, 0 and null, 1 or null, 0 or null, not null, not 0, not 'abc', not '1', 2 is true, 0 is false, null is not true, 'x' is true
select 1 between 0 and 2, 1 not between 0 and 2, null between 1 and 2, 1 between null and 0, 5 between 1 and null
select 1 in (), null in (), 1 in (1, null), 2 in (1, null), 2 not in (1, null), '1' in (1), 1 in ('1')
select 1 is 1, 1 is null, null is null, 1 is not distinct from 1, 1 is distinct from null
select 'abc' like 'A%', 'abc' like 'a_c', 'a%c' like 'a\%c' escape '\', 'abc' like null, 5 like '5', 'é' like 'É', 'abc' not like 'b%'
select 'abc' glob 'a*', 'abc' glob 'A*', 'a*c' glob 'a[*]c', 'abc' glob '*[b-d]', 'a-c' glob 'a[a-]c', 'x' glob '[^y]'
select length('héllo'), length(x'0102'), length(12.5), length(null), upper('é a'), lower('ÀB'), octet_length('é')
select name, boss from person where name is not null order by +1, -(-2)
select name, rowid from person where rowid < 9 order by 1 collate nocase desc, 2
select boss as name, count(*), min(name) from person group by 1 collate nocase order by +1
select name as boss, boss as name from person where rowid < 9 order by boss collate nocase, name
select count(*) from person group by -5000000000
select name, min(pay), max(rowid) from person where name is not null group by boss
select typeof(cast('9e15' as numeric)), typeof(cast('2e15' as numeric)), typeof(cast('-2251799813685248.0' as numeric)), typeof(cast('1e17' as numeric))
select hex(substr(cast(x'410042' as text), 2)), hex(substr(cast(x'410042' as text), -1)), min(-1.0, -1), max(1, 1.0), min(1, 1.0)
select substr('hello', 2, 3), substr('hello', -3), substr('hello', 0, 2), substr('hello', 4, 10), substr('hello', 3, -2), substr('hello', -2, -2), substr('hello', 9), substr(x'010203', 2)
select trim('  a '), ltrim('xxay', 'x'), rtrim('abab', 'ba'), trim('éaé', 'é'), replace('aXbX', 'X', '--'), replace('a', '', 'b'), instr('hello', 'l'), instr('é1', '1')
select round(2.5), round(-2.5), round(1.005, 2), round(1234.5678, 2), round(12, 1), round('3.7'), abs(-3), abs(-2.5), abs('x'), sign(-2), sign('a')
select hex('abc'), hex(12), hex(null), char(72, 105), unicode('é'), quote_it from (select 'q' as quote_it)
select typeof(1), typeof(1.0), typeof('a'), typeof(x'00'), typeof(null), typeof(1 + 1.0), typeof('1' + 1), typeof(1 || 1)
select cast('12abc' as int), cast('1.9' as int), cast(-1.9 as int), cast('1e2' as int), cast('abc' as real), cast(5 as text), cast('5.0' as numeric), cast('5.5' as numeric), cast(1e20 as int), cast(x'3132' as int), typeof(cast('a' as blob)), cast(null as int)
select 'it''s', "name" from city where id = 1
select [name], `size` from city where id = 1
select name as "a b", size "c" from city where id = 1
select id + 1 as n from city where n > 3 order by n
select -id from city order by -id limit 2
select id from city order by 1 desc limit 1
select id from city limit 2, 2
select id from city limit -1 offset 3
select id from city limit 2 offset '1'
select null order by 1
select name from (select name from person order by pay desc limit 2) order by name
select rowid, oid, _rowid_, id from city where rowid = 2
select c.rowid from city c where c.rowid in (1, 3) order by 1
select type, name, tbl_name from sqlite_master where type = 'index' and name not like 'sqlite%' order by name
select name from sqlite_schema where type = 'table' order by name
select date('2024-01-31', '+1 month'), date('2024-03-31', '-1 month'), date('2024-02-29', '+1 year'), date('2024-02-30'), date('nope'), date(null)
select datetime(0, 'unixepoch'), datetime(1700000000, 'unixepoch', '+1 day', 'start of day'), time('12:34'), time('12:34:56.789'), datetime('2024-01-01T10:00:00+02:00'), datetime('2024-01-01 10:00Z')
select julianday('2000-01-01 12:00'), unixepoch('2024-01-01'), strftime('%Y/%m/%d %H-%M-%S', '2024-05-06 07:08:09'), strftime('%j %w %s %f', '2024-12-31 23:59:59.5'), date('2024-05-06', 'weekday 0'), date('2024-05-06', 'start of year', '+9 months', 'weekday 2')
select strftime('%Y', born) y, count(*) from person group by y order by y
select julianday('2024-03-01') - julianday('2024-02-01'), date(2460000.5), date('2024-01-01', '+1.5 days'), time('10:00', '-90 minutes'), date('2024-12-31', '+36 hours')
select p.*, c.name from person p join city c on p.city_id = c.id where p.id = 1
select count(*) from person where name in ('Ana', 'Bo') and (city_id = 1 or pay = 900)
select a.id, b.id from person a join person b on a.pay = b.pay and a.id < b.id order by 1, 2
select sum(a.id * b.id) from person a join person b on b.city_id = a.city_id
select c.name, sum(p.pay) from city c left join person p on p.city_id = c.id group by c.id order by c.id
select c.country, count(p.id), max(p.born) from city c left join person p on p.city_id = c.id group by c.country having count(p.id) > 0 order by 1
select count(*) from (select 1 from person group by city_id)
select 1 where exists (select 1 from city) and not exists (select 1 from city where size > 9999)
select iif(1 > 2, 'a', 'b'), iif(null, 1, 2), 1 == 1, 1 <> 2, 1 != 1, 'a' || null, 'a' || 1 || 2.0
select '' is null, length(''), '' = 0, '' < 0, x'' = '', 1 < 'a', 1e400, -1e400, 1e-400
select abs(-9223372036854775808)
select sum(x) from (select 9223372036854775807 as x union all select 1)
select avg(x), total(x) from (select 9223372036854775807 as x union all select 1)
select x from (select 1 as x union all select 'a' union all select null union all select 2.5 union all select x'00') order by x desc
select x from (select 1 as x union all select 'a' union all select null union all select 2.5) order by x nulls last
"""

def written():
    file = path("shop.db")
    con = connect(file)
    con.executescript(SHOP)
    for sql in WRITTEN.strip().split("\n"):
        # Which of 'Berlin' and 'berlin' a UNION shows has changed.
        if not (OLD and "union select name from person" in sql): compare(con, file, sql, " order by " in sql)
    con.close()
    # Selects that run for each row around them. One value can't be made positive, which is an error only for a row that is asked for.
    file = path("inside.db")
    con = connect(file)
    con.executescript("create table t(x); create table u(y, z); insert into t values (1),(2),(3),(4),(5),(6),(7),(-9223372036854775808); insert into u values (1,-9223372036854775808),(1,42)")
    for sql in ["select (select distinct count(*) from u where y = t.x) from t", "select distinct count(*) from t join u on u.y = t.x", "select distinct sum(u.y) from t join u on u.y = t.x",
                "select (select count(*) from u where z = 8 and y = abs(t.x)) from t where x < 0", "select (select abs(z) from u where y = t.x order by rowid desc limit 1) from t",
                "select (select z from u where y = t.x order by rowid limit 1) from t", "select (select z from u where y = t.x order by rowid desc limit 1 offset 1) from t", "select (select group_concat(z) from u where t.x = y) from t"]: compare(con, file, sql, True)
    check("an error in a row that doesn't fit", run(file, "select (select count(*) from u where abs(z) > 0 and y = t.x) from t where x = 2")[1], 2)
    con.close()

def large():
    file = path("large.db")
    con = connect(file)
    con.execute("create table people (id integer primary key, name text, city text collate nocase, age int, score real, note text)")
    con.execute("create table orders (id integer primary key, person int, amount real, count int, day text)")
    names = ["name%d" % rng.randrange(20000) for _ in range(30000)]
    con.execute("begin")
    con.executemany("insert into people values (?,?,?,?,?,?)", ((i, rng.choice(names), rng.choice(WORDS), rng.randrange(100), rng.uniform(-1000, 1000), None if i % 7 else "n" * rng.randrange(200)) for i in range(1, 120001)))
    con.executemany("insert into orders values (?,?,?,?,?)", ((i, rng.randrange(1, 130000), round(rng.uniform(0, 500), 2), rng.randrange(-5, 50), "2024-%02d-%02d" % (rng.randrange(1, 13), rng.randrange(1, 29))) for i in range(1, 300001)))
    con.execute("commit")
    for indexes in (False, True):
        if indexes:
            con.execute("create index by_person on orders (person)"); con.execute("create index by_age on people (age, score)"); con.execute("create index by_name on people (name)")
        for sql, ordered in [
            ("select count(*) from orders", 1), ("select count(*), sum(count), min(amount), max(day) from orders", 1), ("select sum(amount), avg(amount), total(count) from orders", 1),
            ("select * from people where age = 42", 0), ("select id, name from people where score > 990 and age < 50", 0), ("select count(*) from people where name like '%99%'", 1), ("select count(*) from people where name glob 'name1*9'", 1),
            ("select age, count(*), sum(score) from people group by age", 0), ("select city, count(*) from people group by city", 0), ("select name, count(*), sum(score), min(id) from people group by name", 0), ("select day, sum(amount), sum(count), avg(count) from orders group by day having count(*) > 10", 0),
            ("select id, score from people order by score desc limit 20", 1), ("select id, age from people order by age, id limit 20 offset 1000", 1), ("select name, id from people order by name, id", 1), ("select city, age, id from people order by city desc, age, id", 1), ("select amount, id from orders order by amount desc, id desc", 1),
            ("select * from orders where id = 77777", 1), ("select * from orders where id between 1000 and 1100 order by id desc", 1), ("select * from orders", 0), ("select * from orders order by id", 1), ("select * from orders order by id desc limit 7", 1), ("select id from orders where person = 5000", 0), ("select count(*) from orders where person > 100000", 1),
            ("select p.city, count(*), max(o.amount) from orders o join people p on p.id = o.person group by p.city", 0), ("select count(*), sum(o.count) from people p join orders o on o.person = p.id where p.age < 10", 1), ("select count(*), count(o.id) from people p left join orders o on o.person = p.id", 1),
            ("select count(distinct name), count(distinct city), sum(distinct age) from people", 1), ("select distinct age from people", 0), ("select age, count(distinct city) from people group by age", 0), ("select age, group_concat(id) from people where id < 50000 group by age", 0), ("select group_concat(score, ' ') from people where age = 3", 0) if not indexes else ("select count(*) from people where age in (3, 5)", 1),
            ("select count(*) from people where id in (select person from orders where amount > 499)", 1), ("select name, (select count(*) from orders o where o.person = p.id) from people p where p.id < 200", 0) if indexes else ("select 1", 1), ("select substr(day, 1, 7) m, sum(amount) from orders group by m order by m", 1), ("select day, count(*) c from orders group by 1 order by c desc, day limit 5", 1),
            ("select max(id), name from people", 1), ("select age, max(score), name from people group by age", 0), ("select strftime('%m', day), count(*) from orders group by 1", 0), ("select sum(id * 9000000000000) from orders", 1), ("select upper(name) || '-' || age from people order by 1, id limit 100", 1), ("select age from people union select count from orders", 0),
        ]: compare(con, file, sql, bool(ordered), loose=indexes or " join " in sql)
    con.close()

def float_text(x):
    """A float as SQLite writes it."""
    text = "%.*g" % (int(DIGITS), x)
    return text if any(c in text for c in ".en") else text + ".0"


def schemas():
    """Tables whose definition says something about how their rows are stored, and queries that depend on it."""
    many = "with recursive c(i) as (select 1 union all select i + 1 from c where i < 2000) "
    lookups = ["select a, b from t where a = 7", "select count(*) from t where a > 1990", "select a from t order by a limit 2", "select a from t order by a desc limit 2"]
    cases = [("create table t(%s)%s; insert into t %s select i, 'r' || i from c" % (columns, rest, many), lookups) for columns, rest in [
        ("a integer primary key desc, b", ""), ("a text primary key desc, b", ""), ("a integer, b, primary key(a desc)", ""), ("a integer, b, primary key(a autoincrement)", ""),
        ("a integer, b, primary key(a desc)", " without rowid"), ("a integer primary key desc, b", " without rowid"), ("a text, b, primary key(a desc)", " without rowid")]]
    cases += [("create table t(%s, b); insert into t(b) values ('x'), ('y')" % column, ["select * from t"]) for column in ['"id" "integer" primary key', "id [INTEGER] primary key", 'id "int" primary key', "id integer(4) primary key", 'id "INTEGER"(4) primary key', 'id "integer" big primary key']]
    cases += [("create table t(a); insert into t values (1); alter table t add column b %s default %s" % (kind, value), ["select typeof(b), b from t"]) for kind in ["", "integer", "text", "real"]
        for value in ["(-5)", "( +7 )", "((5))", "Null", "(Null)", "-'3'", "-9223372036854775808", "(-(5))", "'x'", "-1.5", "true", "x'41'", "('it''s')", "abc", "-'abc'", "-'5 x'", "-x'3132'"]]
    cases += [("create table t(a, b default (datetime('now'))); insert into t values (1, 2)", ["select * from t"]),
        ("create table t(a, b collate nocase); insert into t values (1, 'xa'), (null, 'yb'); create index i1 on t(a is null); create index i2 on t(b like 'x%'); create index i3 on t(b collate binary desc, a asc)", ["select * from t", "select * from t where b = 'XA'", "select * from t order by b collate binary desc"]),
        ("create table t(a primary key, b) without rowid; insert into t values (1, 2); create index i on t(b is null)", ["select * from t"]),
        ("create table t(a, b); insert into t values (1, 'y'), (1, 'x'), (1, 'y'), (2, 'w'), (2, 'y'), (2, 'y'), (1, 'w'), (2, 'x')", ["select x.a, (select distinct b from t where a = x.a order by b limit 1 offset 2) from t x group by 1", "select x.a, 'w' in (select distinct b from t where a = x.a order by b desc limit 4) from t x group by 1"]),
        ("create table t(a integer primary key, b); insert into t with recursive c(i) as (select 1 union all select i + 1 from c where i < 60000) select i, case when i > 59990 then 'late' || (i % 20) else 'v' || (i % 3) end from c", ["select count(*) from (select distinct b from t limit 5)", "select count(*) from (select distinct b from t limit 10)", "select count(*) from (select distinct b from t limit 100)"])]
    for k, (made, queries) in enumerate(cases):
        file = path("schema%d.db" % k)
        con = connect(file)
        con.executescript(made + ";")
        for sql in queries: check("%s; %s" % (made, sql), run(file, sql)[:2], ("".join("|".join("" if v is None else v.decode() if isinstance(v, bytes) else float_text(v) if isinstance(v, float) else str(v) for v in row) + "\n" for row in con.execute(sql)).encode(), 0))
        con.close()
    file = path("schema0.db")
    for sql, said in [("with x as (select 1 as v), a as (with b as (select v from x) select v from b) select v from (with x as (select 2 as v) select v from a)", b"1\n"),
            ("with x as (select 1 as v), a as (select v from x) select v from (with x as (select 2 as v), b as (select v from a union all select v from x) select v from b)", b"1\n2\n")]: check(sql, run(file, sql)[:2], (said, 0))
    cut = path("cut.db")
    con = connect(cut); con.executescript("create table t(a); create index i on t(a); pragma writable_schema = on; update sqlite_schema set sql = 'CREATE INDEX i ON t(' where name = 'i';"); con.close()
    out, status, err = run(cut, "select * from t")
    check("a definition that ends too early", (out, status, "trap" in err), (b"", 2, False))
    for sql in ["with recursive t(n) as (select 1 union all select n + 1 from t where n < 2) select * from t", "with c as (select a from t), t as (select 1 as a) select * from c", "with t as (select a from t) select * from t", "select 1 = not"]:
        out, status, err = run(file, sql)
        check("%s is refused" % sql, (out, status, "trap" in err), (b"", 2, False))

def output():
    con, file, tables = new_file("out.db", 60)
    con.execute("create table w (a text, \"b c\" text, n real)")
    # No control characters and no zero bytes: there the versions of the sqlite3 program differ among themselves.
    con.executemany("insert into w values (?,?,?)", [(rng.choice(["a b", "plain", "", None, 'say "hi"', "it's", "x,y", "é", "two\nlines", "semi;colon"]), rng.choice(["q", None, "1"]), rng.choice(REALS + [None])) for _ in range(80)])
    con.executemany("insert into w values ('r', 'r', ?)", [(struct.unpack("d", struct.pack("Q", rng.getrandbits(64)))[0],) for _ in range(1500)] + [(rng.uniform(-1, 1) * 10 ** rng.randrange(-8, 18),) for _ in range(1500)] + [(rng.randrange(10 ** rng.randrange(1, 18)) / 10 ** rng.randrange(1, 12),) for _ in range(1500)])
    if OLD: con.executemany("update w set n = 0.5 where rowid = ?", [(r,) for r, x in con.execute("select rowid, n from w").fetchall() if halfway(x) or x and halfway(x * 2)])
    con.commit()
    con.close()
    version = subprocess.run([PROGRAM, "--version"], capture_output=True, text=True).stdout.split()[0]
    theirs17 = len(subprocess.run([PROGRAM, ":memory:", "select 1.0/3"], capture_output=True, text=True).stdout) > 18
    print("the sqlite3 program is version %s" % version)
    digits = ["--digits", "17" if theirs17 else "15"]
    for sql in ["select * from w", "select a, \"b c\" as x, count(*), n+1, max(n) from w group by a", "select 1 where 0", "select A, W.\"B C\", [n] from w limit 3", "select round(n, 3), round(n), cast(n as text), n || '' from w", "select 1 as a, 2 as a, 'x'", "select max( a ) , 1+1 from w", "select * from (select a, n*2 from w where abs(n) < 1e300)", "select count(*) over_all from w"]:
        for mode, header in [([], []), ([], ["-header"]), (["-csv"], []), (["-csv"], ["-header"]), (["-json"], [])]:
            if mode == ["-json"] and "from w" in sql and "count" not in sql: sql = sql + (" where" if " limit" not in sql and ")" not in sql[-1] and "where" not in sql else "  --") + " abs(n) < 1e300" if " limit" not in sql and "where" not in sql else sql
            theirs = subprocess.run([PROGRAM, *mode, *header, file, sql], capture_output=True)
            ours = subprocess.run([TOOL, *digits, *("-" + x for x in mode + header), file, sql], capture_output=True)
            a, b = ours.stdout, theirs.stdout
            if mode == ["-json"] and not theirs17:
                # Those versions write 18 digits in JSON only.
                a, b = [[tuple(as_json(v) for v in r.values()) for r in json.loads(x or b"[]")] for x in (a, b)]
                if len(a) == len(b) and all(len(x) == len(y) and all(p == q or (isinstance(p, float) and abs(p - q) <= 1e-14 * abs(p)) for p, q in zip(x, y)) for x, y in zip(a, b)): a = b
            if mode == ["-csv"] and b"\r\n" not in b: a = a.replace(b"\r\n", b"\n")
            if theirs.returncode == 0: check("%s %s: %s" % (mode, header, sql), a, b)
    check("the query comes from standard input", run(file, data=b"select count(*)\nfrom w;\n")[0], b"4580\n")
    check("--tables", run("--tables", file)[0].split(), [b"t0", b"t1", b"t2", b"w"])
    con = connect(file)
    check("--schema", run("--schema", file)[0].decode().rstrip().split("\n"), "\n".join(r[0] + ";" for r in con.execute("select sql from sqlite_schema where sql is not null")).split("\n"))
    con.close()

def refused():
    con = connect(path("r.db"))
    con.execute("create table t (a integer primary key, b text, c real)"); con.execute("insert into t values (1, 'x', 1.5), (2, 'y', 2)")
    con.execute("create table g (a int, b int generated always as (a + 1))"); con.execute("create view v as select a, b from t")
    con.close()
    before = (sorted(os.listdir(FOLDER)), open(path("r.db"), "rb").read())
    for sql in ["insert into t values (3, 'z', 0)", "update t set b = 1", "delete from t", "drop table t", "create table x (a)", "create index i on t (b)", "alter table t rename to u", "vacuum", "pragma journal_mode = wal", "pragma table_info(t)", "attach 'x' as y", "begin", "reindex", "analyze",
        "select 1; delete from t", "select a from t; select b from t", "with x as (select 1) delete from t", "replace into t values (1, 2, 3)", "select row_number() over (order by a) from t", "select random()", "select * from t right join g on 1", "select nothing(a) from t", "select missing from t", "select * from missing", "select a from t where", "select (1, 2) = (1, 2)",
        "select a from t where b regexp 'x'", "select * from g", "select json_extract(b, '$') from t", "select a -> 'x' from t", "with recursive r(n) as (select 1 union all select n + 1 from r) select * from r", "select a from t order by 5", "select a, b from t union select a from t", "select sum(count(*)) from t", "select a from t where sum(a) > 1", "select printf('%d', a) from t", "select ? from t", "select :x",
        "select \"nope\" from t", "select t.a from t x", "select a from t, t", "select length() from t", "select abs(1, 2)", "", "   -- nothing", "explain select 1", "select 'open", "select a from t group by sum(a)", "select a from t limit 'x'", "values (1)", "select a from t indexed by i", "select max(a) from t where b match 'x'", "select 1 +", "select * from t natural full join g", "select date('now', 'localtime')"]:
        out, status, err = run(path("r.db"), sql)
        check("refused: %r" % sql, (out, status, err.startswith("gabsql: ")), (b"", 2, True))
    check("nothing was written", (sorted(os.listdir(FOLDER)), open(path("r.db"), "rb").read()), before)
    check("a view", run(path("r.db"), "select b from v where a = 2"), (b"y\n", 0, ""))
    check("no such file", run(path("none.db"), "select 1")[1], 2)
    open(path("text.db"), "w").write("this is no database, " * 100)
    check("a text file", run(path("text.db"), "select 1")[:2], (b"", 2))
    con = connect(path("wide.db")); con.execute("pragma encoding = 'UTF-16le'"); con.execute("create table t (a)"); con.close()
    check("UTF-16", run(path("wide.db"), "select 1 from t")[:2], (b"", 2))
    open(path("empty.db"), "w").close()
    check("an empty file is an empty database", run(path("empty.db"), "select count(*) from sqlite_schema"), (b"0\n", 0, ""))
    if PROGRAM:
        for spare in (8, 32, 200):
            file = path("spare%d.db" % spare)
            subprocess.run([PROGRAM, file], input=(".filectrl reserve_bytes %d\nvacuum;\ncreate table t(a integer primary key, b);\nwith recursive n(i) as (select 1 union all select i+1 from n where i<3000) insert into t select i, printf('%%.*c', i %% 4000, 'x') from n;\n" % spare).encode(), capture_output=True)
            con = connect(file)
            check("%d bytes of each page are reserved" % spare, open(file, "rb").read(21)[20] >= spare, True)
            compare(con, file, "select a, b from t"); con.close()

def broken():
    con, file, tables = new_file("whole.db", 300)
    con.execute("pragma journal_mode = delete"); con.execute("create table big (a integer primary key, b text)"); con.execute("begin")
    con.executemany("insert into big values (?, ?)", ((i, "word%d" % i * (1 + i % 90)) for i in range(4000))); con.execute("commit"); con.execute("create index big_b on big (b)"); con.close()
    good = open(file, "rb").read()
    size = struct.unpack(">H", good[16:18])[0]; size = 65536 if size == 1 else size
    ended = {}
    sqls = ["select * from big", "select count(*), sum(length(b)) from big", "select b, count(*) from big group by b order by b", "select * from big where b = 'word77'", "select * from big where a = 1234", "select a.a from big a join big b on a.b = b.b", "select * from sqlite_schema"] + ["select * from %s order by 1" % t.name for t in tables]
    for k in range(40 * ROUNDS // 2):
        d = bytearray(good)
        how = rng.randrange(5)
        if how == 0: d = d[:rng.randrange(len(d))]
        elif how == 1:
            for _ in range(rng.randrange(1, 200)): d[rng.randrange(100, len(d))] = rng.randrange(256)
        elif how == 2:
            # The heads of pages: their kind, how many cells, where those are, and the page to the right.
            for _ in range(rng.randrange(1, 12)): d[rng.randrange(len(d) // size) * size + rng.randrange(40)] = rng.choice([0, 1, 2, 5, 10, 13, 255, rng.randrange(256)])
        elif how == 3: d[rng.randrange(16, 100)] = rng.randrange(256)
        else:
            # A page in the place of another: trees that go round in circles.
            for _ in range(rng.randrange(1, 6)):
                a, b = rng.randrange(1, len(d) // size), rng.randrange(1, len(d) // size)
                d[a * size:(a + 1) * size] = d[b * size:(b + 1) * size]
        open(path("bad.db"), "wb").write(d)
        sql = rng.choice(sqls)
        out, status, err = run(path("bad.db"), sql, limit=20)
        ended[status] = ended.get(status, 0) + 1
        count[part] = count.get(part, 0) + 1
        if status not in (0, 2) or (status == 2 and not err.startswith("gabsql: ")):
            shutil.copy(path("bad.db"), "/tmp/gabsql-bad-%d.db" % k)
            fault("damage %d by way %d: %s" % (k, how, sql), "status %d: %s" % (status, err), "kept as /tmp/gabsql-bad-%d.db" % k)
    print("damaged files: %d read, %d refused" % (ended.get(0, 0), ended.get(2, 0)))

def logs():
    file = path("wal.db")
    con = connect(file)
    con.execute("pragma journal_mode = wal"); con.execute("pragma wal_autocheckpoint = 0")
    con.execute("create table t (a integer primary key, b text)")
    def add(n): con.execute("begin"); con.executemany("insert into t(b) values (?)", (("v%d" % i * 20,) for i in range(n))); con.execute("commit")
    add(500); con.execute("pragma wal_checkpoint"); add(300); con.execute("update t set b = 'new' where a % 7 = 0"); add(9)
    kept = {x: open(file + x, "rb").read() for x in ("", "-wal", "-shm")}
    run(file, "select * from t")
    check("the log and its index stay as they are", {x: open(file + x, "rb").read() for x in kept}, kept)
    compare(con, file, "select * from t")
    wal = kept["-wal"]
    size = struct.unpack(">I", wal[8:12])[0]
    def beside(name, log):
        """What SQLite says and what we say of a file with this log."""
        for who in ("a", "b"):
            open(path(name + who), "wb").write(kept[""]); open(path(name + who + "-wal"), "wb").write(log)
        ours = run("--json", path(name + "a"), "select a, b from t")
        c = connect(path(name + "b")); theirs = [{"a": a, "b": b} for a, b in c.execute("select a, b from t")]; c.close()
        check("log %s" % name, (json.loads(ours[0] or b"[]"), ours[1]), (theirs, 0))
    beside("whole", wal)
    beside("none", b"")
    for k in range(25):
        cut = rng.randrange(len(wal)) if k % 2 else 32 + rng.randrange(len(wal) // (size + 24)) * (size + 24)
        beside("cut%d" % k, wal[:cut])
        d = bytearray(wal); d[rng.randrange(len(d))] ^= 1 << rng.randrange(8)
        beside("bit%d" % k, bytes(d))
    # New transactions at the start of an old log.
    con.execute("pragma wal_checkpoint(restart)"); add(3)
    compare(con, file, "select * from t")
    con.close()
    file = path("journal.db")
    con = connect(file)
    con.execute("create table t (a integer primary key, b text)"); add(3000)
    con.execute("pragma cache_size = 5"); con.execute("begin"); con.execute("update t set b = 'half'")
    shutil.copy(file, path("hot.db")); shutil.copy(file + "-journal", path("hot.db-journal"))
    check("a hot journal", run(path("hot.db"), "select count(*) from t")[:2], (b"", 2))
    con.execute("rollback")
    open(path("hot.db-journal"), "wb").close(); shutil.copy(file, path("hot.db"))
    check("a journal that is empty", run(path("hot.db"), "select count(*) from t")[:2], (b"3000\n", 0))
    con.execute("begin immediate"); con.execute("update t set b = 'mine' where a = 1")
    check("somebody has begun to write", run(file, "select count(*) from t")[:2], (b"3000\n", 0))
    con.execute("commit"); con.execute("begin exclusive")
    check("somebody writes", run(file, "select count(*) from t")[:2], (b"", 2))
    con.execute("commit"); con.close()

WRITER = """
import random, sqlite3, sys, time
con = sqlite3.connect(sys.argv[1], isolation_level=None, timeout=30)
end = time.time() + float(sys.argv[2])
while time.time() < end:
    con.execute("begin immediate")
    for _ in range(40):
        a, b, n = random.randrange(1, 60001), random.randrange(1, 60001), random.randrange(100)
        con.execute("update t set n = n - ? where id = ?", (n, a)); con.execute("update t set n = n + ? where id = ?", (n, b))
    con.execute("commit")
    if random.random() < 0.1: con.execute("pragma wal_checkpoint(truncate)").fetchall()
    time.sleep(random.random() * 0.01)
"""

def moving():
    for mode in ("delete", "wal"):
        file = path("moving-%s.db" % mode)
        con = connect(file)
        con.execute("pragma journal_mode = %s" % mode); con.execute("create table t (id integer primary key, n int, pad text)")
        con.execute("begin"); con.executemany("insert into t values (?, 1000, ?)", ((i, "p" * 100) for i in range(1, 60001))); con.execute("commit"); con.close()
        p = subprocess.Popen([sys.executable, "-c", WRITER, file, "5"])
        read = failed = 0
        while p.poll() is None:
            out, status, err = run(file, "select sum(n), count(*) from t" if rng.random() < 0.5 else "select n from t")
            if status == 0:
                read += 1
                lines = out.split()
                check("the sum while others write, " + mode, lines[0] == b"60000000|60000" if len(lines) == 1 else (len(lines), sum(map(int, lines))) == (60000, 60000000), True)
            else: failed += 1; check("why it stopped, " + mode, (status, err.startswith("gabsql: ")), (2, True))
        check("%s: a writer went on beside it" % mode, p.returncode, 0)
        check("%s: something was read" % mode, read > 0, True)
        print("%s: %d answers and %d refusals beside a writer" % (mode, read, failed))
    # Somebody who knows nothing of locks writes while the first rows wait to be read.
    file = path("moving-delete.db")
    p = subprocess.Popen([TOOL, file, "select * from t"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    first = p.stdout.read(100)
    with open(file, "r+b") as f: f.seek(5000); f.write(b"x")
    out, err = p.communicate(timeout=60)
    check("a change without a lock stops it", (len(first), p.returncode, b"changed while" in err), (100, 2, True))

print("seed %d, Python's SQLite %s, %s digits" % (SEED, sqlite3.sqlite_version, DIGITS))
started = time.time()
for part in WANTED:
    globals()[part]()
    print("%-8s %d checks, %.0f s" % (part, count.get(part, 0), time.time() - started))
if KEEP: print("files are in " + FOLDER)
else: shutil.rmtree(FOLDER)
print("%d checks, %d unexplained differences, %d answers that differ only in the last digits of a sum, in upper and lower case or as 0 and 0.0, %d answers where SQLite gives ours in another version or without an index" % (sum(count.values()), len(wrong), near, versions))
sys.exit(1 if wrong else 0)
