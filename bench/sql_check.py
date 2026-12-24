#!/usr/bin/env python3
"""Checks gabsql against SQLite itself.

Usage: sql_check.py [FOLDER WITH THE TOOLS] [--seed N] [--rounds N] [--keep] [PART]...

Parts: queries (random tables, data and queries beside Python's sqlite3 module), large (the same on a file that is read
on all cores), output (list, CSV and JSON beside the sqlite3 program), refused (what must stop before any output),
broken (damaged files must end with an error, never a crash or a hang), logs (write-ahead logs and rollback journals),
moving (another program changes the file meanwhile).

Rows count in their order only where ORDER BY settles it. A sum of floats may differ in its last digits where a query
joins tables or an index offers several ways to go, because SQL fixes no order there. Those are counted apart.
"""
import hashlib, json, math, os, random, shutil, sqlite3, struct, subprocess, sys, tempfile, time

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
PARTS = ["queries", "large", "output", "refused", "broken", "logs", "moving"]
BIN = args[0] if args and args[0] not in PARTS else os.path.join(HERE, "..", "bin")
WANTED = [a for a in args if a in PARTS] or PARTS
TOOL = os.path.join(os.path.abspath(BIN), "gabsql")
PROGRAM = shutil.which("sqlite3")
rng = random.Random(SEED)
count, wrong, near, versions = {}, [], 0, 0
part = ""
FOLDER = tempfile.mkdtemp(prefix="gabsql-check-")

plain = sqlite3.connect(":memory:")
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

def key(row): return [(0, 0) if v is None else (1, float(v), type(v).__name__, repr(v)) if isinstance(v, (int, float)) else (2, v) for v in row]

def same(a, b, loose):
    if type(a) is not type(b): return False
    if isinstance(a, float):
        if a == b: return True
        # What was printed with 15 digits reads as another number.
        if DIGITS == "15" and "%.15g" % a == "%.15g" % b: return True
        return loose and abs(a - b) <= 1e-9 * max(abs(a), abs(b), 1.0)
    return a == b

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
    if text and program_agrees(name, sql, ordered): versions += 1
    elif text: fault(*text)

def compare_once(con, name, sql, ordered, loose):
    global near
    try: theirs, bad = [tuple(as_json(v) for v in r) for r in con.execute(sql)], None
    except sqlite3.Error as e: theirs, bad = None, str(e)
    out, status, err = run("--json", name, sql)
    count[part] = count.get(part, 0) + 1
    if bad:
        return None if status == 2 else (sql, "sqlite3 fails with: " + bad, "status %d, %r" % (status, out[:300]))
    # A column that isn't the same in all rows of a group has no one value beside two of min and max.
    if status == 2 and "more than one min or max" in err: return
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

def value(kind, small):
    x = rng.random()
    if x < 0.1: return None
    if x < 0.2: kind = rng.choice(["INT", "REAL", "TEXT", "BLOB"])
    if "INT" in kind or "BOOL" in kind: return rng.randrange(6) if small else rng.choice(INTS) if rng.random() < 0.3 else rng.randrange(-1000, 1000)
    if "REAL" in kind or "DOUB" in kind or "DEC" in kind or "NUM" in kind: return rng.choice(REALS) if rng.random() < 0.3 else round(rng.uniform(-100, 100), rng.randrange(4)) if rng.random() < 0.5 else rng.uniform(-1e3, 1e3)
    if "BLOB" in kind and rng.random() < 0.7: return rng.choice([b"", b"abc", b"\x00\x01", b"12", bytes(rng.randrange(256) for _ in range(rng.randrange(12)))])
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
            "cast(%s as text)", "cast(%s as integer)", "cast(%s as real)", "cast(%s as numeric)", "cast(%s as blob)", "(-%s)", "(~%s)", "(not %s)", "+%s", "octet_length(%s)", "concat(%s, '-', {b})", "concat_ws(',', %s, {b})",
            "date(%s)", "datetime(%s, 'unixepoch')", "date(%s, '+1 month', 'start of month', '-1 day')", "strftime('%%Y-%%m %%H:%%M:%%S %%j %%w %%s', %s)", "julianday(%s)", "time(%s, '+90 minutes')", "datetime(%s, 'weekday 1')", "unixepoch(%s)"])
        if "concat(" in f or "concat_ws" in f and sqlite3.sqlite_version_info < (3, 44): f = "coalesce(%s, {b})"
        return f.replace("{b}", b.replace("%", "%%")) % a
    if x < 0.96: return "case when %s then %s else %s end" % (test(ts, 0), a, b)
    return "case %s when %s then %s when %s then 'two' end" % (a, literal(), b, literal())

def test(ts, deep=2):
    x = rng.random()
    if deep and x < 0.35: return "(%s %s %s)" % (test(ts, deep - 1), rng.choice(["and", "and", "or"]), test(ts, deep - 1))
    c, kind = column(ts)
    if x < 0.7: return "%s %s %s" % (c, rng.choice(["=", "=", "<", "<=", ">", ">=", "<>", "is", "is not", "=="]), literal(kind) if rng.random() < 0.85 else column(ts)[0])
    if x < 0.76: return "%s %sbetween %s and %s" % (c, rng.choice(["", "not "]), literal(kind), literal(kind))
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
    kind = rng.choice(["plain", "plain", "where", "where", "order", "order", "group", "group", "whole", "join", "join", "left", "distinct", "union", "from", "in", "scalar", "exists", "limit", "grouped order", "with"])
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
        go("select * from %s where %s %sin (select %s from %s u%s)" % (source, column(ts)[0], rng.choice(["", "not "]), column([(u, "u")])[0], u.name, rng.choice(["", " where %s" % test([(u, "u")], 1)])))
    elif kind == "scalar":
        u = rng.choice(tables)
        a, b = column(ts)[0], column([(u, "u")])[0]
        if rng.random() < 0.5: go("select %s, (select max(%s) from %s u) from %s%s" % (a, b, u.name, source, where))
        else: go("select %s, (select count(*) from %s u where %s = %s) from %s%s limit 50" % (a, u.name, a, b, source, where) if not t.indexed else "select sum((select count(*) from %s u where %s = %s)) from (select * from %s limit 40) t" % (u.name, a, b, t.name) if t.rowid else "select 1")
    elif kind == "exists":
        u = rng.choice(tables)
        go("select count(*) from %s where %sexists (select 1 from %s u where %s = %s)" % (source, rng.choice(["", "not "]), u.name, column(ts)[0], column([(u, "u")])[0]))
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

def output():
    con, file, tables = new_file("out.db", 60)
    con.execute("create table w (a text, \"b c\" text, n real)")
    # No control characters and no zero bytes: there the versions of the sqlite3 program differ among themselves.
    con.executemany("insert into w values (?,?,?)", [(rng.choice(["a b", "plain", "", None, 'say "hi"', "it's", "x,y", "é", "two\nlines", "semi;colon"]), rng.choice(["q", None, "1"]), rng.choice(REALS + [None])) for _ in range(80)])
    con.executemany("insert into w values ('r', 'r', ?)", [(struct.unpack("d", struct.pack("Q", rng.getrandbits(64)))[0],) for _ in range(1500)] + [(rng.uniform(-1, 1) * 10 ** rng.randrange(-8, 18),) for _ in range(1500)] + [(rng.randrange(10 ** rng.randrange(1, 18)) / 10 ** rng.randrange(1, 12),) for _ in range(1500)])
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
            if theirs.returncode == 0: check("%s %s: %s" % (mode, header, sql), ours.stdout, theirs.stdout)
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

print("seed %d, Python's SQLite %s, %s digits" % (SEED, sqlite3.sqlite_version, DIGITS))
started = time.time()
for part in WANTED:
    globals()[part]()
    print("%-8s %d checks, %.0f s" % (part, count.get(part, 0), time.time() - started))
if KEEP: print("files are in " + FOLDER)
else: shutil.rmtree(FOLDER)
print("%d checks, %d unexplained differences, %d sums that differ in their last digits only, %d answers that versions of SQLite disagree on" % (sum(count.values()), len(wrong), near, versions))
sys.exit(1 if wrong else 0)
