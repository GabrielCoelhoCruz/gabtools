#!/usr/bin/env python3
"""Compares gabjq with jq: the same filters on the same documents, their output and exit status.

Usage: jq_check.py [GABJQ] [--seed N] [--count N]

Many documents go through each filter at once, one per line, so that a start of jq checks many cases. What is
compared: everything printed, in its order, and the status. Not compared: the text of errors on standard error.
A filter that gabjq refuses (jq accepts it, gabjq exits before any output and says that it isn't supported) is counted
by itself. Every other difference is printed and makes the check fail.
"""
import json, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def option(name, default):
    if name in args:
        i = args.index(name); value = args[i + 1]; del args[i:i + 2]; return int(value)
    return default
SEED = option("--seed", 1)
COUNT = option("--count", 600)
GABJQ = args[0] if args else os.path.join(HERE, "..", "bin", "gabjq")
JQ = "/usr/bin/jq"
rng = random.Random(SEED)

FIXED = r"""
.
.a
.a.b.c
.a?
.["a"]
."a"
."a"."b"
.a["b"]?
.[0]?
.[-1]?
.[1.7]?
.[-0.5,-1.5,-9.5]?
getpath([-0.5])?
del(.[-0.5]?)?
del(.[-1.5]?)?
(.[-1.5]? = 5)?
has(-0.5,-1,1.5)?
.[]?
.. 
[..]
[.[]?]
[.[]?|.a?]
.[1:]?
.[:-1]?
.[1:2]?
.[-2:]?
.a,.b
.a?,.b?
{a:1,b:.}
{a:(1,2),b:(3,4)}
{"x":1,"y":[1,2,{"z":null}]}
{(.a?|tostring):1}
{"a b":1}
{a:.a?|.b?}
[.[]?|select(. != null)]
.a // "none"
(.a? // .b?) // 3
[.[]? // 1]
if . then 1 else 2 end
if .a? then .a elif .b? then .b else "no" end
if . then 1 end
[.[]?|if . then "t" else "f" end]
type
length?
try length catch "error"
try keys catch "error"
keys_unsorted?
to_entries?
try with_entries(.value|=tostring) catch "error"
try map(.+1) catch "error"
try map_values(empty) catch "error"
try add catch "error"
try sort catch "error"
try sort_by(.a) catch "error"
try group_by(type) catch "error"
try unique catch "error"
try unique_by(length) catch "error"
try [min,max] catch "error"
try min_by(length) catch "error"
try max_by(type) catch "error"
try flatten catch "error"
try flatten(1) catch "error"
try reverse catch "error"
tostring
tojson
tojson|fromjson
[tostring,tojson]|join("-")
@json
@text
@html
@uri
@base64
@base64|@base64d
[.,1]|try @csv catch "error"
[.,"a\tb"]|try @tsv catch "error"
try @sh catch "error"
@json "x\(.)y"
"x\(.)y\(1+1)"
"a\(1,2)b\(3,4)"
[paths]
[paths(type=="number")]
[path(..)]
[path(.a?,.b?)]
[path(.[]?)]
[path(.[]?.a?)]
[path(.a?|.b?)]
[tostream]
fromstream(tostream)
[tostream]|fromstream(.[])
[1|truncate_stream([[0],1],[[1,0],2],[[1,0]],[[1]])]
[getpath(["a","b"])?]
try getpath(["a",0,"b"]) catch "error"
try setpath(["a"];1) catch "error"
try setpath([0];1) catch "error"
try setpath(["x","y"];.) catch "error"
try delpaths([["a"],["b"]]) catch "error"
try delpaths([[0],[1]]) catch "error"
try del(.a) catch "error"
try del(.[0]) catch "error"
try del(.[0,1]) catch "error"
try del(.[1:]) catch "error"
try del(.[]) catch "error"
try del(.a,.b) catch "error"
try del(..|select(. == null)) catch "error"
try (.a = 1) catch "error"
try (.a |= 5) catch "error"
try (.a += 1) catch "error"
try (.a -= 1) catch "error"
try (.a *= 2) catch "error"
try (.a /= 2) catch "error"
try (.a //= 7) catch "error"
try (.a = (1,2)) catch "error"
try (.a += (1,2)) catch "error"
try (.[] += 1) catch "error"
try (.[]? |= (.,1)) catch "error"
try (.[] |= empty) catch "error"
try (.a.b.c = 1) catch "error"
try (.a[2] = 1) catch "error"
try (.[1:] = ["x"]) catch "error"
try (.[1:] |= map(1)) catch "error"
try ((.a,.b) = 9) catch "error"
try (.. |= .) catch "error"
try (to_entries|from_entries) catch "error"
try walk(if type == "number" then .+1 else . end) catch "error"
walk(if type == "object" then with_entries(.key |= ascii_upcase) else . end)
. == .
. as $x | [$x,$x]
. as [$a,$b] | [$b,$a]
. as {a:$x} | $x
. as {a:$x,b:[$y,{c:$z}]} | [$x,$y,$z]
. as {$a,$b} | [$a,$b]
. as {"a":$x} | $x
[.[]? as $x | $x]
[.[]? as [$a,$b] | {a:$a,b:$b}]
reduce .[]? as $x (0; . + 1)
reduce .[]? as $x ([]; [$x] + .)
reduce range(5) as $x (0; empty)
reduce range(5) as $x (0; .+$x, .*2)
[foreach range(5) as $x (0; .+$x)]
[foreach range(5) as $x (0; .+$x; [$x,.])]
[foreach range(3) as $x (0; .+$x, 10; [$x,.])]
[foreach range(3) as $x (0; empty; .)]
[foreach .[]? as [$a] (null; $a; .)]
reduce range(100) as $i ([]; . + [$i])
reduce range(100) as $i ({}; .["k\($i % 7)"] += $i)
reduce range(50) as $i ([]; .[$i % 5] += $i)
reduce range(20) as $i (""; . + "\($i),")
reduce range(30) as $i ({}; . + {"\($i)": $i})
reduce range(30) as $i ({}; .["\($i % 4)"][$i % 3] = $i)
[limit(3; .[]?)]
[limit(3; repeat(1))]
[limit(0; 1,2)]
[limit(-1; 1,2)]
[limit(1,2; 5,6,7)]
[first(.[]?)]
[last(.[]?)]
[first(range(10;0;-3))]
[range(5)]
[range(2;5)]
[range(0;10;3)]
[range(5;0;-2)]
[range(0;1;0.3)]
[range(0,1;3,4)]
[range(0,1;2;1,2)]
[1|until(. > 100; . * 3)]
[1|while(. < 100; . * 3)]
[1|repeat(. * 2; . > 100)]?
[2|recurse(if . < 20 then . * . else empty end)]
[recurse(.[]?; . != null)]
[recurse]
isempty(.[]?)
isempty(empty)
isempty(1,error("x"))
[any,all]?
any(.[]?; . == 1)
all(.[]?; . != null)
[.[]?|any(.[]?; . != null)]
[.[]?|numbers]
[.[]?|strings,booleans,nulls]
[.[]?|arrays,objects,iterables,scalars,values]
[.[]?|not]
[true,false,null,1]|map(not)
[.[]?|. == null, . != 1]
[1,2] < [1,3], {"a":1} < {"a":2}, "a" < "b", null < false, [] < {}, 1 <= 1, 2 >= 3, "a" > 1
[{"a":1,"b":2},{"a":3},{"b":0},{"c":1,"a":1}]|sort
[1,1.0,1.00,"1",null,[1],{"a":1},{"a":1.0}]|unique
[nan]|sort,.[0]<1,(.[0]==.[0])
[nan,1,null]|sort
nan > nan, nan < nan
[infinite,-infinite,nan]
[infinite,-infinite,nan]|map(isinfinite),map(isnan),map(isnormal),map(tostring)
[1,2.5,-3.7]|map(floor),map(ceil),map(round),map(sqrt),map(fabs),map(trunc)
[pow(2;10),pow(2;0.5),pow(9;-1)]
[pow((1,2);(3,4))]
[1,10,100]|map(log10),map(log2),map(exp2?),map(log)
[0,1,2]|map(exp),map(exp10),map(exp2)
5 % 3, -5 % 3, 5 % -3, 5.9 % 3.1, 1e19 % 7
try (1 % 0) catch ., try (1 / 0) catch ., try (0 / 0) catch .
1 + 2 * 3 - 4 / 2, -(1 + 2), 10 - 3 - 2, 2 * 3 % 4
1 // 2 // 3, (null // empty // 3), [(null,1,2) // 9], [empty // 9]
[(null,false) // (7,8)]
try error("x") catch ., try error({a:1}) catch .a, (try error(null) catch .)
[(1,error("x"),2)?]
[.[]? | try error catch .]
try (try error("x") catch error("y")) catch .
[(1,2,error("x"),3) | try . catch 9]?
(try error("\(1)") catch .) + "z"
[label $f | 1, break $f, 2]
[label $f | range(10) | ., (select(. == 3) | break $f)]
[label $a | label $b | 1, break $a, 2]
[range(5) | label $l | if . == 2 then break $l else . end]
def f: 1; f
def f(x): x * 2; f(3)
def f($a; $b): $a + $b; f(1; 2)
def f($a; $b): [$a,$b]; [f(1,2;3,4)]
def f(a; $b): [a,$b,b]; [f(1,2;3,4)]
def fac: if . <= 1 then 1 else . * (. - 1 | fac) end; 10 | fac
def f(g): def h: g | g; h; 3 | f(. + 1)
def f(x): x as $y | def g: $y; g; [f(1,2)]
def f: def g: 3; g; f
[recurse(if type == "array" then .[] else empty end)]
def r: if type == "array" then map(r) else 1 end; r
[1,2,3] | IN(2), IN(.[]; 2, 3), (.[] | IN(2, 3))
[1,[2,[3]]] | flatten, flatten(0), flatten(1)
INDEX({"id":1},{"id":2}; .id)
[[1,2],[3,4,5]] | transpose
[[1,2],[3,4]] | [combinations]
[[0,1]|combinations(2)]
[1,2,1,2] | indices([1,2]), indices(1), indices([]), .[[1,2]], index(2), rindex(2)
"abXab" | indices("ab"), indices(""), index("b"), rindex("b"), index("z")
"a,b, c" | split(", "), split(""), split(","), . / ","
"" | split(","), split(""), length
"a1b22c" | [scan("[0-9]+")], [scan("([a-z])([0-9])")], [splits("[0-9]+")], split("[0-9]"; null)
"test" | test("T"), test("T"; "i"), test("t$"), test(["T","i"]), [match("t"; "g").offset]
"foo bar foo" | [match("(?<n>foo)( x)?"; "g")]
"foo bar" | capture("(?<a>\\w+) (?<b>\\w+)")
"foo bar" | sub("o"; "0"), gsub("o"; "0"), gsub("(?<l>[a-z])o"; "<\(.l)>"), gsub("\\s"; ""), sub("^"; ">"), gsub("$"; "<")
"abc" | gsub(""; "-"), gsub("x*"; "-"), gsub("(?<l>[a-z])"; "\(.l)-"), [match(""; "g").offset], gsub("B"; "x"; "i")
"aXbX" | gsub("x"; "-"; "i"), sub("(?<x>X)"; "\(.x)\(.x)"), [match("x"; "gi").offset]
"a\nb\n" | [match("b$").offset], [match("^b").offset], test("a.b"), [match("$"; "g").offset]
"aéb" | [match("b").offset], [match("\\w+").length], .[1:2], length, utf8bytelength, explode, @uri, ascii_upcase, ascii_downcase
"a é ü" | [scan("\\w")], [match(" "; "g").offset], gsub(" "; "")
"2024-01-02" | capture("(?<y>\\d{4})-(?<m>\\d{2})-(?<d>\\d{2})") | map_values(tonumber)
"a.b.c" | split("."), [splits("[.]")], ltrimstr("a."), rtrimstr(".c"), startswith("a"), endswith("c"), ltrimstr(1)
"x" * 3, "x" * 0, "ab" * 1.5, "x" * 0.5, "x" * -1
[65,8364,128512] | implode
"abc" | explode | implode
"1.50","12","-3e2"," 7 " | tonumber
["1","x"] | map(tonumber?)
"abc" | contains("b"), inside("xabcx")
{"a":[1,2,{"b":3}]} | contains({"a":[1]}), contains({"a":[{"b":3}]}), contains({"b":1})
["foobar","baz"] | contains(["bar"]), contains(["x"])
[1,2,3] | has(0), has(5), (.[1:] | length), .[1:][0], first, last, nth(1), nth(1; .[]), .[-1:]
{"a":1,"b":null} | has("a"), has("c"), has("b"), (.b | values), keys, length, map(1), map_values(. // 0), add
{"a":{"b":1}} * {"a":{"c":2}}, {"a":1} * {"a":{"b":2}}, {"a":1} + {"a":2,"b":3}
[1,2,1] - [1], [3,1] + [2], null + 1, {} + null
[0.50000000000000002, 0.50000000000000001, 0.5000000000000000200, -0.12345678901234567, 1e-7, 100000000000000000001, 100000000000000000000, 1e400] | sort, sort_by(.), unique, group_by(.), sort_by(-.)
[[1,0.50000000000000002],[1,0.50000000000000001],[0.25,"x"],[1],[],[1,null],["a",1],["a"],["\u0061",0],[1,[2]]] | sort, .[:9] | sort, unique, group_by(.[0]), sort_by(.[0], .[1]), sort_by(.[1])
[1,"b",null,"a",0.12345678901234567,true,false,"\u0062",nan,-1] | sort, unique, (map([.]) | sort)
[3,1,2] | sort, sort_by(-.), min, max, add, add / length, index(1), (. - [1] | length)
[{"a":1,"b":2},{"a":2,"b":1},{"a":1,"b":3}] | group_by(.a), unique_by(.a), sort_by(.b), sort_by(.a, .b), min_by(.b), max_by(.a), map(.a) 
[{"key":"a","value":1},{"k":"b","v":2},{"name":"c","value":3}] | from_entries
[[1,2],[3]] | .[][0], .[0][1], [.[] | length], map(add), (.[0] |= map(. * 2)), .[0][0] = 9
[1,null,2] | map(values), map(. // 0), del(.[] | select(. == null)), (map(select(. != null)) | length)
[1.0, 1.10, 100000000000000000001, 1e2, 1e1000, 0.1e-6, .5, 1.]
[1e-5,1e-4,1e15,1e16,1e17,1e18,1e19,1.5e300,123456789012345678,0.1+0.2,1/3,3.0,-0]|map(. * 1)
1.10, -1.10, 1.10 + 0, (1.10 | tostring), {"a":1.0}
100000000000000000001 == 100000000000000000000, 1.0 == 1, 0.1 + 0.2 == 0.3
[limit(5; range(1; infinite))]
$__loc__, {$__loc__}
1 as $x | 2 as $y | [$x,$y,$x+$y]
1 as $x | {$x, y:$x, "z":$x, "w\(1)":2, @base64 "x":3}
[.[]? | {a, b}?]
{"if":1,"and":2} | .if, .and, {if}
[1,2,3] as [$a, $b] | $a + $b, ([$a,$b] | add)
"\u00e9\ud83d\ude00\t\"\\/" | ., length, @json, tojson
"<&'\">" | @html, @uri, @sh, @csv "\([.])", @tsv "\([.])", @base64
[1,"a",null,true,1.5] | @csv, @tsv, @sh
"a" as $x | "b" as $y | $x + $y | ascii_upcase
[.[]?] | length as $n | $n
now | type
input_line_number | type
splits("a")?
[splits("x"; null)?]
ltrimstr("a"), rtrimstr("a")
try ascii_downcase catch "error"
try explode catch "error"
try (. + 1) catch "error"
try (. - 1) catch "error"
try (. * 2) catch "error"
try (. / 2) catch "error"
try (. % 2) catch "error"
try (-.) catch "error"
try tonumber catch "error"
try has("a") catch "error"
try has(0) catch "error"
try contains("a") catch "error"
try join(",") catch "error"
try join("") catch "error"
try test("a") catch "error"
try split("a") catch "error"
try startswith("a") catch "error"
try implode catch "error"
try transpose catch "error"
try floor catch "error"
try fromjson catch "error"
try index("a") catch "error"
try (.["a","b"]) catch "error"
try .[0] catch "error"
try pick(.a) catch "error"
[.[]?]|try pick(.[0]) catch "error"
.a.b.c.d?
# a comment
[1, # one
error
error("x")
.[]
.a.b
1, error("x"), 2
{"a":1} | .a, .b, error
empty
[.[]?|tostring|length]
splits
$x
{
.a.
foo(1)
1 +
[1,2
"abc
if 1 then 2
.[] as $x
reduce . as $x
@foo
{a:1,}
1..2
1.2.3
[.1.]
1e99999999999999999999
[-1e99999999999999999999, 1.5e3, 1.e2]
try path(error("a","b")) catch .
[path(error(empty))]
[match("a*"; "gn").string]
test("x*|b"; "n")
[1e-400 < 2e-400, 1e400 < 2e400, 4.94e-324 < 4.95e-324, 0 == 0.0, 0 == 0e10, 1e2 == 100]
[.. | numbers] | [min, max, (sort | length)]
"[0, 1e-400, -0, -1e-400]" | fromjson | [.[0] < .[1], .[1] < .[0], .[2] > .[3], .[0] == .[2]]
"[0, 1e-400, -1e-400, 0e-500, 2e-400, -3, 1e400, -1e400]" | fromjson | sort | map(. < 0, . > 0)
"[0.50000000000000001, 0.5, 5e-1, 0.49999999999999999]" | fromjson | sort, unique, min, max
[1e1000, 1e999999999, 1e1000000000, 1e0000000001, 1e-1000]
[-1.5e-0000000003, 0e99999999999999999999, 1e-99999999999999999999]
gsub("a*"; "-"; "n")
""".strip("\n").split("\n")
# These are jq's own error texts.
MESSAGES = r"""
try (.a.b) catch .
try (.[0]) catch .
try .[] catch .
try keys catch .
try length catch .
try (. + {}) catch .
try (. - 1) catch .
try ({} - .) catch .
try (. * {}) catch .
try (-.) catch .
try has("a") catch .
try has(0) catch .
try error catch .
try ([.] | implode) catch "error"
try (. as [$a] | $a) catch .
try ({(.): 1}) catch "error"
""".strip("\n").split("\n")

TEXTS = ["", "a", "b", "abc", "a b", "é", "x\ty", "\"q\"", "10", "-1.5", "a,b", "\u0001", "😀", "null", "A", "\x7f", "line\n", "\\", "a/b", "日本", "aa"]
KEYS = ["a", "b", "c", "d", "a b", "é", "", "0", "key", "value", "longer_name", "x\"y"]
NUMBERS = ["0", "1", "-1", "2", "3", "10", "1.5", "-0.25", "1.0", "1.10", "1e3", "1E-7", "0.00001", "123456789", "12345678901234567890", "-0", "0.1", "1e2", "3.14159", "100", "0.0000001", "1.7976931348623157e308", "123456789012345678"]

def document(depth):
    """A random JSON document as text, so that numbers and escapes keep their spelling."""
    kind = rng.random()
    if depth <= 0 or kind < 0.45:
        k = rng.randrange(8)
        if k == 0: return "null"
        if k == 1: return rng.choice(["true", "false"])
        if k < 5: return rng.choice(NUMBERS)
        return json.dumps(rng.choice(TEXTS), ensure_ascii=rng.random() < 0.5)
    gap = rng.choice(["", "", "", " "])
    if kind < 0.72:
        return "[" + gap + ("," + gap).join(document(depth - 1) for _ in range(rng.randrange(5))) + gap + "]"
    keys = [rng.choice(KEYS) for _ in range(rng.randrange(6))]
    return "{" + gap + ("," + gap).join(json.dumps(k, ensure_ascii=rng.random() < 0.5) + ":" + gap + document(depth - 1) for k in keys) + gap + "}"

def number(): return rng.choice(["0", "1", "2", "3", "-1", "1.5", "10", "0.5", "1.0", "100"])
def text(): return json.dumps(rng.choice(["a", "b", "", "ab", "x", " ", "é", ",", "c"]), ensure_ascii=False)

def place(depth):
    """A random filter that jq accepts on the left of an update."""
    k = rng.randrange(14 if depth > 0 else 7)
    if k == 0: return "."
    if k == 1: return "." + rng.choice(["a", "b", "c", "d"])
    if k == 2: return ".[%s]" % rng.choice(["0", "1", "-1", "2"])
    if k == 3: return ".[]"
    if k == 4: return '.["%s"]' % rng.choice(["a", "b", "é"])
    if k == 5: return "." + rng.choice(["a", "b"]) + "?"
    if k == 6: return ".[]?"
    if k == 7: return "(%s | %s)" % (place(depth - 1), place(depth - 1))
    if k == 8: return "(%s, %s)" % (place(depth - 1), place(depth - 1))
    if k == 9: return "(%s | select(%s))" % (place(depth - 1), value(depth - 1))
    if k == 10: return ".."
    if k == 11: return "(if %s then %s else %s end)" % (value(depth - 1), place(depth - 1), place(depth - 1))
    if k == 12: return "first(%s)" % place(depth - 1)
    return "(%s // %s)" % (place(depth - 1), place(depth - 1))

def value(depth, names=()):
    """A random filter."""
    f = lambda: value(depth - 1, names)
    if depth <= 0:
        k = rng.randrange(10)
        if k < 3: return "."
        if k < 5: return "." + rng.choice(["a", "b", "c"]) + rng.choice(["?", "?", ""])
        if k == 5: return number()
        if k == 6: return text()
        if k == 7 and names: return "$" + rng.choice(names)
        if k == 8: return rng.choice(["null", "true", "false", "[]", "{}", "empty"])
        return ".[]?"
    k = rng.randrange(36)
    if k < 3: return "(%s | %s)" % (f(), f())
    if k < 5: return "(%s, %s)" % (f(), f())
    if k < 8: return "(%s %s %s)" % (f(), rng.choice(["+", "-", "*", "/", "%"]), f())
    if k < 10: return "(%s %s %s)" % (f(), rng.choice(["==", "!=", "<", "<=", ">", ">="]), f())
    if k == 10: return "(%s %s %s)" % (f(), rng.choice(["and", "or", "//"]), f())
    if k == 11: return "[%s]" % f()
    if k == 12: return "{a: (%s), (%s): 1, b}" % (f(), text())
    if k == 13: return "{(%s | tostring): (%s)}" % (f(), f())
    if k == 14: return "(if %s then %s else %s end)" % (f(), f(), f())
    if k == 15: return "(try (%s) catch %s)" % (f(), rng.choice(['"error"', "1"]))
    if k == 16: return "(%s)?" % f()
    if k == 17:
        n = rng.choice(["x", "y"])
        return "(%s as $%s | %s)" % (f(), n, value(depth - 1, names + (n,)))
    if k == 18: return "(reduce (%s) as $x (%s; %s))" % (f(), f(), value(depth - 1, names + ("x",)))
    if k == 19: return "[foreach (%s) as $x (%s; %s; %s)]" % (f(), f(), value(depth - 1, names + ("x",)), value(depth - 1, names + ("x",)))
    if k == 20: return "[limit(%s; %s)]" % (rng.choice(["1", "2", "3", "0"]), f())
    if k == 21: return rng.choice(["first(%s)", "[last(%s)]", "isempty(%s)", "[path(%s)?]" % place(1) + "|[%s]"]) % f()
    if k == 22: return '"<\\(%s)>"' % f()
    if k < 26: return "(%s | %s)" % (f(), rng.choice(["length", "keys", "tostring", "tojson", "type", "add", "sort", "unique", "reverse", "flatten", "to_entries", "min", "max", "not", "any", "all", "tonumber", "floor", "ascii_downcase", "explode", "@base64", "@html", "@uri", "@json", "@sh", "@csv", "@tsv", "values", "scalars", "transpose", "first", "last", "[..]", "[paths]", "utf8bytelength", "from_entries", "ascii_upcase", "abs?", "implode?|1"]))
    if k == 26: return "(%s | %s(%s))" % (f(), rng.choice(["map", "sort_by", "group_by", "unique_by", "min_by", "max_by", "map_values", "with_entries", "any", "all", "select", "walk"]), f())
    if k == 27: return "(%s | %s(%s))" % (f(), rng.choice(["has", "contains", "inside", "index", "rindex", "indices", "startswith", "endswith", "ltrimstr", "rtrimstr", "split", "join", "IN"]), f())
    if k == 28: return "(%s | .[%s:%s])" % (f(), rng.choice(["", "0", "1", "-1"]), rng.choice(["1", "2", "-1", "5"]))
    if k == 29: return "(%s | .[%s])" % (f(), f())
    if k == 30: return "(%s = %s)" % (place(depth - 1), f())
    if k == 31: return "(%s |= %s)" % (place(depth - 1), f())
    if k == 32: return "(%s %s %s)" % (place(depth - 1), rng.choice(["+=", "-=", "*=", "//="]), f())
    if k == 33: return "del(%s)" % place(depth - 1)
    if k == 34: return "(label $l | %s, break $l, 1)" % f()
    return "(def f(g): [g, .]; f(%s))" % f()

FLAGS = [["-c"], ["-c"], ["-c"], [], ["-r"], ["-cS"], ["-S"], ["-j"], ["-ce"], ["--tab"], ["--indent", "1"], ["-ca"], ["-ra"], ["-ja"], ["-s", "-c"], ["-c", "-n"]]

def run(tool, flags, filter, data, zone="UTC"):
    try:
        p = subprocess.run([tool, *flags, filter], input=data, capture_output=True, timeout=10, env={"HOME": "/x", "PATH": "/bin", "TZ": zone})
        return p.stdout, p.returncode, p.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return None, "timeout", ""

def compare(case):
    flags, filter, data, *zone = case
    theirs = run(JQ, flags, filter, data, *zone)
    ours = run(GABJQ, flags, filter, data, *zone)
    if theirs[1] == "timeout" or theirs[1] < 0: return "skipped", case, theirs, ours
    if theirs[:2] == ours[:2]: return "same", case, theirs, ours
    if theirs[1] == 3 and "syntax error" in theirs[2] and ours[1] != 3: return "looser", case, theirs, ours
    # A refusal comes before any output.
    if "supported" in ours[2] and not ours[0] or (ours[1] == 3 and "not defined" in ours[2]): return "refused", case, theirs, ours
    return "different", case, theirs, ours

def smaller(case):
    """The first single document that still differs, to show a short example."""
    flags, filter, data, *zone = case
    if len(data) > 100000: return compare(case)
    for line in data.split(b"\n"):
        one = (flags, filter, line + b"\n", *zone)
        r = compare(one)
        if r[0] == "different": return r
    return compare(case)

def large():
    """Inputs over a megabyte, which gabjq cuts up. Some are made so that a cut falls inside of a value."""
    few = [document(3) for _ in range(300)]
    many = [rng.choice(few) for _ in range(12000)]
    record = lambda i: '{"id":%d,"s":"x,{\\"id\\":%d","in":[{"id":1},{"id":2}],"n":%s}' % (i, i, rng.choice(NUMBERS))
    records = [record(i) for i in range(20000)]
    lists = {
        "elements": "[" + ",".join(many) + "]",
        "records": "[" + ",".join(records) + "]",
        "spaced": "[ " + ", ".join(records) + " ]\n",
        "pretty": json.dumps([json.loads(r) for r in records[:12000]], indent=2),
        "deep": "[[" + ",".join(records) + "],[" + ",".join(records[:9]) + "]]",
        "numbers": "[" + ",".join(str(i) for i in range(200000)) + "]",
        "texts": "[" + ",".join(json.dumps(rng.choice(TEXTS) + ",\"a\",") for _ in range(120000)) + "]",
        "broken end": "[" + ",".join(records) + ",]",
        "broken middle": "[" + ",".join(records[:9000]) + ",,1," + ",".join(records[9000:]) + "]",
        "two lists": "[" + ",".join(records) + "][" + ",".join(records[:9000]) + "] 5 6",
    }
    lines = {
        "lines": "\n".join(records) + "\n",
        "mixed lines": "\n".join(many),
        "pretty values": "\n".join(json.dumps(json.loads(r), indent=2) for r in records[:12000]),
        "broken line": "\n".join(records[:15000] + ["{oops"] + records[15000:]),
        "values over lines": "\n".join(r.replace(",", ",\n") for r in records),
        "one long": '{"items":[' + ",\n".join(records) + "]}",
    }
    out = []
    for text in lists.values():
        for flags, f in [(["-c"], "."), ([], "."), (["-c"], ".[]"), (["-c"], ".[] | .id?"), (["-c"], "[.[] | .id?]"), (["-c"], "map(.id)"), (["-c"], ".[] | .id"), (["-c"], "length"), (["-ce"], ".[] | select(.id? == 5) | .n"), ([], "[.[] | select(.id? == 5)]"), (["-c"], "[.[] | empty]"), (["-c"], "map(.id?) | add"), (["-c"], "map(.n?) | [.[:9][], (map(tostring) | sort | .[-3:][])]"), (["-c"], "map(.id?, nan, infinite) | [length, .[1] < 1, .[2]]"), (["-S"], "map(.in?) | .[:2]"), (["-c"], "map(.id) | length"), (["-j"], ".[]"), (["-c"], ".[] | if .id? == 7000 then halt else .id? end"), (["-c"], ".[] | if .id? == 7000 then (1, error) else .id? end"), (["-ce"], "[.[] | if .id? == 7000 then halt else 1 end]"), (["-c"], ".[1]"), (["-c", "-s"], "length"), (["-c"], "[limit(3; .[])]"), (["--tab"], "map(.in?)")]: out.append((flags, f, text.encode()))
    for text in lines.values():
        for flags, f in [(["-c"], "."), (["-c"], ".id?"), (["-c"], ".id"), (["-c", "-s"], "length, .[7]"), (["-c", "-s"], "map(.id?)"), (["-c", "-n"], "[inputs | .id?] | length"), (["-c", "-n"], "reduce inputs as $x (0; . + 1)"), (["-r"], ".s?"), (["-R"], "length"), (["-c"], "[., input] | length"), (["-ce"], "select(.id? == 5)")]: out.append((flags, f, text.encode()))
    return out

def dates():
    """Times written, read and taken apart, in UTC and where the clocks change.

    Left out: in other zones jq 1.7.1 gives strftime the local zone's name, and strflocaltime the name and offset of its
    winter, which 1.8.1 has right; a time without a day, for which it makes up one of the week; and what macOS's C library does in its
    own way, such as an hour more for a %z in summer."""
    mac = sys.platform == "darwin"; parts = "aAbBcCdDeFgGHIjmMnprRStTuUVwWxXyY%"; more = "" if mac else "klP"
    marks = [""] if mac else ["", "", "", "-", "_", "0", "^", "#", "5", "05", "_4", "-3", "E", "O"]
    shape = lambda ps: "".join(rng.choice(["", " ", "/", "T", "é", "x"]) + "%" + rng.choice(marks) + rng.choice(ps) for _ in range(rng.randint(1, 5)))
    # The C library of macOS writes four digits for the year 1 and has no way back for times before 1970.
    when = lambda: rng.choice([0, 1 if mac else -1, 1425599621, 951782400, 4102444800, 253402300800, 5 if mac else -62135596800, rng.randrange(0 if mac else -10**10, 10**11), rng.randrange(0, 2 * 10**9), rng.randrange(0, 2 * 10**9)])
    out = []; numbers = lambda n: "\n".join(str(when()) + rng.choice(["", "", ".5", ".678", ".25"]) for _ in range(n)).encode()
    for zone in ("UTC", "America/New_York", "Europe/Paris"):
        for f in ["gmtime", "localtime", "gmtime|mktime", "localtime|mktime", "gmtime|todate", "todate", "todate|fromdate", "todateiso8601|fromdateiso8601", "localtime|strftime(\"%c\")", "gmtime|strflocaltime(\"%F %T\")", "strflocaltime(\"%F %T %j %a\")", "[gmtime|.[5] = 3.9|mktime]"]:
            # jq means a failure by -1 and -2, so it calls the last two seconds before 1970 an error.
            some = numbers(12); out.append((["-c"], f, re.sub(rb"(?m)^-1(\.\d+)?$", b"-3", some) if "mktime" in f or "from" in f else some, zone))
        for _ in range(60): out.append((["-c"], "%s(%s)" % (rng.choice(["strftime", "strflocaltime"]), json.dumps(shape(parts + more + ("Zsz" if zone == "UTC" else "")), ensure_ascii=False)), numbers(8), zone))
        for f in ["%Y-%m-%d %H:%M:%S", "%d %b %Y %I:%M %p", "%A %B %d %Y", "%D %T", "%F %R", "%c", "%e/%m/%y", "%Y %j", "%d%m%Y", *([] if mac else ["%a, %d %b %Y %H:%M:%S %z"]), " %Y  -  %m-%d", "%C%y %m %d"]: out.append((["-c"], "todate|fromdate|strftime(%s)|strptime(%s)|., mktime" % (json.dumps(f), json.dumps(f)), "\n".join(str(rng.randrange(0, 2 * 10**9)) for _ in range(8)).encode(), zone))
    texts = ["2015-03-05T23:51:47Z", "2015-03-05T23:51:47.123Z", "2015-03-05", "2015-3-5T1:2:3Z", "2015-02-31T00:00:00Z", "2015-13-01T00:00:00Z", *([] if mac else [" 2015-03-05T23:51:47Z"]), "2015-03-05T23:51:47Z ", "2015-03-05T24:00:00Z", "x", "", "2015-03-05T23:51:60Z", *([] if mac else ["15-03-05T23:51:47Z"])]
    all_kinds = "\n".join([*map(json.dumps, texts), "null", "true", "[]", "{}", "[1]", "[2015,2,5,23,51]", '["a",2,5,23,51,47,4,63]', "[2015,14,35,23,51,47,4,63]", "[2015,-3,5,23,51,-47,4,63]", "[2015.9,2.9,5,23,51,47.9,4,63]", "1e18", "-1e18", "[1960,0,1,0,0,0,0,0]"]).encode()
    out += [(["-c"], "try %s catch ." % f, all_kinds) for f in ["fromdate", "todate", "gmtime", "localtime", "mktime", "strftime(\"%F\")", "strflocaltime(\"%F\")", "strptime(\"%Y-%m-%dT%H:%M:%SZ\")", "strptime(\"%Y-%m-%dT%H:%M:%SZ\")|mktime", "strptime(\"%Y-%m-%d\")", "strptime(5)"]]
    out += [(["-c", "-n"], f, b"") for f in ["[now|type]", "now|todate|length", "now - (now|gmtime|mktime) | . >= 0 and . < 2", "0|strftime(\"%Y\", \"%m\")", "0|try strftime(\"\") catch .", "66269537032780800|gmtime|mktime", *([] if mac else ["\"+0560\"|try strptime(\"%z\") catch .", "\"2015-03-05 +0530\"|strptime(\"%F %z\")|., mktime"]), "date", "dateadd(\"seconds\"; 1)", "datesub(\"seconds\"; 1)", "[1425599621|strftime(\"%Y\", \"%H\")]"]]
    return out

def main():
    start = time.time()
    docs = "\n".join(["null", "1", '"a"', "[1,2,3]", '{"a":1,"b":[1,{"c":2}]}', '{"b":2,"a":{"b":{"c":{"d":3}}}}', '[{"a":1},{"a":null,"b":2},[3,4],"x"]', "[]", "{}", '{"a":1,"a":2,"\\u0061":3}', "[[1,2],[3,4]]", "false", '["a","b","a"]', "[1.0,1.10,1e2]", '[null,false,{"a":[]}]'] + [document(3) for _ in range(25)]).encode() + b"\n"
    cases = [(["-c"], f, docs) for f in FIXED + MESSAGES]
    for flags in FLAGS: cases += [(flags, f, docs) for f in [".", ".[]?", "[.,.]", '"é\\(.)"', "empty", ".a?"]]
    for _ in range(COUNT):
        some = "\n".join(document(rng.randrange(4)) for _ in range(12)).encode() + b"\n"
        cases.append((rng.choice(FLAGS), value(rng.choice([1, 2, 2, 3])), some))
    texts = [b"", b" ", b"1 2 3", b'1"a"2', b"[1,2", b'{"a":1 "b"}', b'{"a"}', b"{'a':1}", b"[1,]", b"tru", b"1 ] 3", b'"abc', b"nul", b"[1 2]", b"{\"a\":}", b"-", b"1.2.3", b"\xef\xbb\xbf[1]", b"01", b".5 1.", b"nan", b'"\\x"', b'"\\u12"', b"[1]]", b"}", b":", b",", b'{"a":1,}', b"[" * 50 + b"]" * 50, b"{1:2}", b"\n\n[1,\n2]\n\n{\"a\"\n:1}\n", b'"a\nb"', b"truefalse", b"1 a"]
    cases += [(["-c"], ".", t) for t in texts] + [(["-c", "-s"], ".", t) for t in texts] + [(["-c", "-n"], "[inputs]", t) for t in texts] + [(["-c"], "[., input]", t) for t in texts[:3]]
    cases += [(["-c", "-n"], f, b"1 2 3 4") for f in ["input", "[inputs]", "input, input", "reduce inputs as $x (0; .+$x)", "[limit(2; inputs)]", "first(inputs)", ".", "[input, (input|.*2)]", "try input catch 1", "[.,input]"]]
    cases += [(f, ".", b"a b\n1\n\nlast") for f in (["-R"], ["-Rs"], ["-Rn"], ["-Rr"])] + [(["-Rn"], "[inputs]", b"a\nb\n"), (["-R"], "split(\" \")", b"a b\nc")]
    cases += [(["-c", "--arg", "x", "1", "--argjson", "y", '{"a":[1.0]}'], f, b"null") for f in ["$x, $y", "$ARGS", "[$x, $y.a]", "{$x, $y}", "$z", "$ENV.HOME, env.PATH"]]
    cases += large() + dates()
    # PART=0/3 to PART=2/3 share one run among three processes.
    part, parts = map(int, os.environ.get("PART", "0/1").split("/")); cases = cases[part::parts]
    count = {"same": 0, "refused": 0, "different": 0, "skipped": 0, "looser": 0}
    refused, shown = {}, 0
    with ThreadPoolExecutor(6) as pool:
        for r in pool.map(compare, cases):
            count[r[0]] += 1
            if r[0] == "refused": refused.setdefault(r[3][2].strip().split("\n")[-1][:110], r[1][1])
            if r[0] == "different" and shown < 25:
                shown += 1
                _, (flags, filter, data, *_zone), theirs, ours = smaller(r[1])
                print("DIFFERENT %s %r on %r\n   jq    %s %r %s\n   gabjq %s %r %s" % (" ".join(flags), filter, data[:200], theirs[1], (theirs[0] or b"")[:300], theirs[2].strip()[:160], ours[1], (ours[0] or b"")[:300], ours[2].strip()[:160]))
    for why, example in sorted(refused.items()): print("refused: %s   e.g. %s" % (why, example[:90]))
    print("%d filters: %d the same, %d refused, %d that only gabjq can read, %d skipped because jq itself didn't finish, %d different. %.0f s" % (len(cases), count["same"], count["refused"], count["looser"], count["skipped"], count["different"], time.time() - start))
    sys.exit(1 if count["different"] else 0)

main()
