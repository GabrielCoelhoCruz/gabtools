#!/usr/bin/env python3
"""Fixed and random awk programs through `gabawk` and the usual awk: output and success have to be equal.

  awk_check.py [COUNT] [SEED]     AWK=/path/to/awk picks another reference: the awk of macOS, gawk or mawk

`for (k in a)` goes in no fixed order. gabawk has the order of the awk of macOS, so there it is compared as it is, and
with gawk and mawk as sorted lines. What the three do differently from each other is left out where they differ:
substr from below 1, numbers like 0x1f, nan and inf as text, %c above 127 or of nothing, NR after `command | getline`,
the sign of -0, NF in END after a changed $0, line ends that macOS takes for separators in split, whole numbers above 1e30,
whether a child's output comes before or after what print wrote, -Ft, and index of nothing. gawk counts letters where
the others count bytes, and mawk has no large É, so they get plain letters. gawk's sub sets its field even when nothing
matched. mawk goes on after 1/0 and has no ** or paragraphs with a set FS.
"""
import atexit, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
TOOL = os.environ.get('GABAWK', str(Path(__file__).resolve().parent.parent/'bin/gabawk')); AWK = os.environ.get('AWK', 'awk')
says = subprocess.run([AWK, '--version'], capture_output=True, stdin=subprocess.DEVNULL); says = (says.stdout+says.stderr).lower()
KIND = 'gawk' if b'gnu awk' in says else 'mawk' if b'mawk' in says else 'macOS'
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(seed)
def pick(*x): return r.choice(x)
WORDS = ['a', 'b', 'ab', 'foo', 'bar', 'foobar', '10', '7', '3.5', '-2', '0', '007', '1e3', 'x=1', 'a,b', 'Foo', 'BAR', 'end', 'a.b', '100', '12345678', '0.1', '.5', '-0.25', '5.', '1e-3', '+4', '3x', 'zz top', '99.99', 'é' if KIND == 'macOS' else 'e']
def text(lines=None, sep=None):
    n = lines or pick(0, 1, 2, 3, 5, 9, 30); out = []
    for _ in range(n):
        s = sep or pick(' ', ' ', '  ', '\t', ','); out.append(pick('', '', ' ') + s.join(r.choice(WORDS) for _ in range(pick(0, 1, 2, 3, 4, 5, 8))))
    return '\n'.join(out) + ('\n' if n and r.random() < .85 else '')
BIG = [text(45_000, ' '), text(45_000), '\n'.join(f'{r.choice("abcdefgh")}{r.randrange(300)} {r.randrange(1000)} {r.randrange(100000)/100} {r.choice(WORDS)}' for _ in range(40_000))+'\n']
RES = ['a', '^a', 'o+', '[0-9]+', '[^ ]b', 'foo|bar', '^$', 'b$', '(ab)+', 'a.b', '[[:upper:]]', 'x*', 'o{2}', '\\.', '^[a-f]*$', '1|2']
def num(d=0):
    k = r.randrange(14 if d < 3 else 6)
    if k < 2: return pick('1', '2', '3', '10', '0.5', '7', '100')
    if k < 4: return pick('$1', '$2', '$3', '$NF', 'NF', 'NR', 'FNR')
    if k == 4: return pick('n', 'm', 'c["a"]', 'length($0)', 'length($1)', 'length(s)')
    if k == 5: return pick('n', 's', '$2')
    if k < 9: return f'({num(d+1)} {pick("+", "-", "*")} {num(d+1)})'
    if k == 9: return f'({num(d+1)} / ({pick("NR", "NF", "2", "8")} + 1))'
    if k == 10: return f'int({num(d+1)})'
    if k == 11: return f'(int({num(d+1)}) % {pick("3", "7", "10")})'
    if k == 12: return f'index({string(d+1)}, {pick(chr(34)+"o"+chr(34), chr(34)+"b"+chr(34), "$1" if KIND == "macOS" else chr(34)+"0"+chr(34))})'
    return f'({cond(d+1)})'
def string(d=0):
    k = r.randrange(13 if d < 3 else 5)
    if k < 3: return pick('$1', '$2', '$0', '$3', '$NF')
    if k == 3: return pick('"x"', '"foo"', '" "', '"a b"', '""', '"10"')
    if k == 4: return pick('s', 't', 's')
    if k < 7: return f'({string(d+1)} {string(d+1)})'
    if k == 7: return f'substr({string(d+1)}, {pick("1", "2", "3")}{pick("", ", 2", ", 4", ", NF")})'
    if k == 8: return f'{pick("toupper", "tolower")}({string(d+1)})'
    if k == 9: return f'sprintf("{pick("%d", "%5d", "%-6d|", "%05d", "%+d")}", {num(d+1)})'
    if k == 10: return f'sprintf("{pick("%s", "%8s", "%-8s|", "%.2s", "%s")}", {pick("$1", "s", string(d+1)) if KIND != "x" else "s"})'
    if k == 11: return f'sprintf("{pick("%.2f", "%g", "%e", "%8.3f", "%.0f", "%G")}", {num(d+1)})'
    return f'({cond(d+1)} ? {string(d+1)} : {string(d+1)})'
def cond(d=0):
    k = r.randrange(9 if d < 3 else 5)
    if k == 0: return f'{num(d+1)} {pick("<", ">", "==", "!=", "<=", ">=")} {num(d+1)}'
    if k == 1: return f'{pick("$1", "$2", "s")} {pick("==", "<", ">", "!=")} {pick(chr(34)+"foo"+chr(34), "$3", "10", "s", chr(34)+"10"+chr(34))}'
    if k == 2: return f'{pick("$0", "$1", "$2", "s")} {pick("~", "!~")} /{r.choice(RES)}/'
    if k == 3: return pick('NR % 2', 'NR > 3', 'NF', 'NF > 2', '$1', '/foo/', '/^a/', '$2')
    if k == 4: return pick('($1 in c)', '("a" in c)', '!$1', '!n', 's')
    if k == 5: return f'({cond(d+1)}) && ({cond(d+1)})'
    if k == 6: return f'({cond(d+1)}) || ({cond(d+1)})'
    if k == 7: return f'!({cond(d+1)})'
    return f'{string(d+1)} {pick("==", "<", "!=")} {string(d+1)}'
def statement(d=0):
    k = r.randrange(26)
    if k < 5: return 'print ' + ', '.join(pick(num, string)() for _ in range(pick(1, 1, 2, 3)))
    if k == 5: return pick('print', 'print $0', 'print $2, $1', 'print NR": "$0', 'print NF')
    if k == 6: return f'n += {num()}'
    if k == 7: return pick('n++', 'm += $2', 'm -= $1', 'n = NR', 'm++', 'n--')
    if k == 8: return f's = {string()}'
    if k == 9: return pick('c[$1]++', 'c[$2] += $3', 'c[$1, NF]++', 'c["a"] = n', 'c[NR % 5] = $1', 'c[$1] = c[$1] "x"', 'delete c[$1]')
    if k == 10: return f't = $1; t = t "{pick("-", "+")}" $2; print t'
    if k == 11: return f'{pick("sub", "gsub")}(/{r.choice(RES)}/, "{pick("", "X", "[&]", "-", chr(92)*2+"&")}"{pick("", ", $1", ", s", ", $2") if KIND != "gawk" else pick("", ", s")}); print'
    if k == 12: return f'{pick("$1", "$2", "$3", "$5")} = {pick(num, string)()}; print; print NF'
    if k == 13 and d < 2: return f'if ({cond()}) {{ {statement(d+1)} }}' + (f' else {{ {statement(d+1)} }}' if r.random() < .5 else '')
    if k == 14: return pick('for (i = 1; i <= NF; i++) x[i] = $i; print x[1]', 'for (i = NF; i > 0; i--) printf "%s ", $i; print ""', 'i = 0; while (i < NF) { i++; if ($i ~ /o/) break }; print i', 'q = 0; for (i = 1; i <= NF; i++) q += $i; print q', 'do { i++ } while (i < 3); print i; i = 0')
    if k == 15: return pick('k = split($0, p, ","); print k, p[1]', 'k = split($1, p, /[a-c]/); print k, p[k]', 'split($0, p); print p[2] + 1', 'k = split($2, p, ""); print k') if KIND != 'mawk' or r.random() < .5 else 'split($0, p); print p[2]'
    if k == 16: return f'if (match($0, /{r.choice(RES)}/)) print RSTART, RLENGTH, substr($0, RSTART, RLENGTH)'
    if k == 17: return pick('NF = 2; print', 'NF--; print' if False else 'NF = 3; print', '$0 = $2 " " $1; print $1, NF', '$(NF+2) = "z"; print; print NF', '$1 = $1; print')
    if k == 18: return f'printf "%s|%d|%.3f\\n", {string()}, {num()}, {num()}'
    if k == 19: return pick('next', 'if (NR > 4) exit', 'if (NR == 3) exit 4', 'if ($1 == "foo") next')
    if k == 20: return 'if ((getline line) > 0) print "got " line'
    if k == 21: return 'print f($1, 3)'
    if k == 22: return pick('if (!z[$1]++) print', 'if ($2 > max) max = $2; print max', 'last = $0; print last', 'print prev; prev = $1')
    return 'print ' + pick(string, num)()
def random_case(i):
    big = i % 10 == 0; rules = []; sums = pick(True, False) if big else False
    if r.random() < .25: rules.append(pick('BEGIN { FS = "," }', 'BEGIN { OFS = "-" }', 'BEGIN { n = 5; s = "q" }', 'BEGIN { FS = "[ ,]+" }', 'BEGIN { ORS = "|\\n" }', 'BEGIN { c["a"] = 1; c["foo"] = 2 }', 'BEGIN { RS = "" }' if KIND != 'mawk' else 'BEGIN { RS = "b" }', 'BEGIN { FS = "\\t" }', 'BEGIN { RS = ";" }', 'BEGIN { OFMT = "%.2f"; CONVFMT = "%.3f" }'))
    for _ in range(pick(1, 1, 2)):
        p = pick('', '', '', cond(), cond(), f'/{r.choice(RES)}/', '/foo/, /bar/', 'NR == 2, NR == 4', f'/{r.choice(RES)}/')
        if sums: rules.append(pick('{ c[$1] += $2 }', '{ n += $3; m++ }', '$2 > 500 { c[$1]++; n += $2 }', '/a1/ { c[$4]++ }', '{ c[length($0)]++; n += NF }', '{ for (i = 1; i <= NF; i++) c[$i]++ }', '{ c[$1] += $3; m -= $2 }'))
        elif p and r.random() < .3: rules.append(p)
        else: rules.append(p + ' { ' + '; '.join(statement() for _ in range(pick(1, 1, 2, 3))) + ' }')
    if sums or r.random() < .5: rules.append(pick('END { print NR, n, m, s }', 'END { for (k in c) print k, c[k] }', 'END { print $0; print NF }' if KIND != 'macOS' else 'END { print }', 'END { for (k in c) n += c[k]; print n; print length(c) }') if not sums else 'END { for (k in c) print k, c[k]; print n, m, NR, $0 }')
    program = '\n'.join(rules)
    if KIND == 'gawk' and 'RS = ""' in program: program = program.replace('/[a-c]/)', '",")')
    if KIND == 'macOS' and 'RS =' in program: program = program.replace('p, ",")', 'p, /,/)').replace('p)', 'p, /[,:]/)')
    if 'f($1' in program: program += '\nfunction f(a, b,  l) { l = a b; if (b > 0) return f(l, b - 1); return l }'
    data = [r.choice(BIG)] if big else [text() for _ in range(pick(1, 1, 1, 2))]
    args = pick([], [], [], ['-F,'], ['-F:'], ['-v', 'n=3'], ['-v', 's=a\\tb'], ['-F[,=]'], ['-F\t'])
    return [*args, program], data, r.random() < .3 and len(data) == 1
DATA = 'alice 30 4.5\nbob 25 3.25\ncarol 35 x\n\ndave  40\t1e2 extra\n'
FIXED = [([*a[:-1], a[-1]] if isinstance(a, list) else [a], [DATA], False) for a in (
    '{print $1}', '{print $NF, $(NF-1+1)}', 'END{print NR}', '$2>28', '$2>28{print $1}', '/a/', '!/a/', 'NR==2,NR==4', '/bob/,/dave/{print NR}', '{s+=$2}END{print s, s/NR}', '{$2="";print}', '{$7="x";print;print NF}', 'BEGIN{while((getline l < ARGV[1])>0)n++;print n}', 'BEGIN{printf "%s %s %d%%\\n","a","b",5}', "{a[NR]=$0}END{for(i=NR;i>0;i--)print a[i]}",
    'BEGIN{print 1e6,1e20,0.1+0.2,100000*100000,1/3,-3.0,1e-5,123456789.123,2^53,-0}', 'BEGIN{print 5%3,-5%3,5.5%2,2^10,2**3,2^3^2,-2^2,!3+1,1-1-1}', 'BEGIN{x="a";x=x x x;print x;print length(x);print (x=="aaa")}', 'BEGIN{print substr("hello",2,3),substr("hello",4),substr("hello",9)"|"}', 'BEGIN{print index("banana","nan"),toupper("aBc"),tolower("DeF")}',
    'BEGIN{n=split("a:b:c",p,":");print n,p[1],p[3];n=split("",p);print n,length(p)}', 'BEGIN{s="aaa";n=gsub(/a/,"b&",s);print n,s;sub(/b/,"\\\\&",s);print s}', 'BEGIN{s="hello";gsub(/l*/,"-",s);print s;gsub(//,".",s);print s}', 'BEGIN{print match("foobar",/o+/),RSTART,RLENGTH;print match("x",/y/),RSTART,RLENGTH}', 'function f(n){return n<2?n:f(n-1)+f(n-2)}BEGIN{print f(18)}', 'function g(a,i){a[i]=i*2}BEGIN{g(z,3);print z[3]}', 'function h(x,  l){l[1]=x;return l[1]}BEGIN{print h(1),h(2)}',
    'BEGIN{a["x"];if("x" in a)print "in";delete a["x"];if(!("x" in a))print "out"}', 'BEGIN{a[1,2]=3;for(k in a){split(k,p,SUBSEP);print p[1],p[2]};if((1,2) in a)print "y"}', 'BEGIN{"echo hi"|getline x;print x;close("echo hi")}', 'BEGIN{while(("echo a;echo b"|getline l)>0)print "l",l}', 'BEGIN{print "b\\na"|"sort";close("sort");print "done"}', '{print|"sort"}END{print "end"}', 'BEGIN{r=system("exit 3");print r}', 'BEGIN{print "x">"/dev/stderr";print "y"}', 'BEGIN{exit 3}END{print "e"}', '{exit}END{print NR,$0}', 'NR==1{next}{print}', '{nextfile}END{print NR}',
    'BEGIN{printf "%5d|%-5d|%05d|%+d|%x|%X|%o|%c|%c|%e|%G|%i\\n",42,42,42,42,255,255,8,65,"hello",12345.678,0.00001,3.9}', 'BEGIN{printf "%5s|%-5s|%.2s|%*d|%-*d|%.*f\\n","ab","ab","abcdef",5,42,5,42,2,3.14159}', 'BEGIN{printf "%#o %#x % d %5.3d\\n",8,255,5,7}', 'BEGIN{CONVFMT="%.2g";a=3.14159;b=a "";print b;OFMT="%.3f";print a,17,1e3}', 'BEGIN{OFS="-";$0="a b c";$1=$1;print;NF=2;print;$5="e";print}', 'BEGIN{$3="x";print;print NF}', 'BEGIN { if (!x) print "unset"; if (x == 0) print "zero"; if (x == "") print "empty" }',
    # What works a text out may change where it comes from.
    '{s=$1; print substr(s, 2, s = 2) "|" s; print substr($1, $1 = 2), $1}', '{i=1; c[1]=$1; c[2]="xy"; print substr(c[i++], i), i, length(c[i++]), i, index(c[i--], "x"), i}', 'function g(t, n) { t = t "z"; s = "new"; return substr(t, n, 2) substr(s, n) } {s=$1; print g(s, 2), s, length(s)}',
    '{s=$0; for (i=1; i<=length(s); i++) if (substr(s, i, 1) == "a") n++; if (s ~ /li/) n+=10; if (match(s, /[0-9]+/)) print RSTART, RLENGTH, index(s, $2), n}', '{s=""; print (s == ""), length(s), index(s, "a"), match(s, /x*/), substr(s, 1) "|"; u = 5; print (u == "5"), length(u), substr(u, 1), u ~ /5/}',
    'BEGIN{a[2]="xy"; print length(a[length(a)]), length(a); print index(a[length(a) + 5], "x"), length(a), substr(a[length(a)], 1), length(a)}' if KIND != 'mawk' else '1',
    '{print substr($9, 1) "|" length(q), length(x[3]), index(q, "a"), (q == ""), (3 in x); $3="long"; print substr($0, 3, NF), length($0), $0 ~ /long$/}',
    '{ if ($3 == 4.5) print "num"; if ($3 < "5") print "str", $3 }', '$2 == "30"', '$2 == 30.0', '$3 < 5', 'BEGIN{print length()}{print length, length($1)}', 'BEGIN{RS="";FS="\\n"}{print NR": "$1"|"$2"|"NF}', 'BEGIN{RS="o"}{print NR": "$0}', 'BEGIN{RS="[0-9]+"}{print NR": "$0}', 'BEGIN{FS=""}{print $2,NF}', 'BEGIN{printf "a" "b" "\\n"; print("x")("y")}', 'BEGIN{print "a" > "/dev/stdout"; print "b"}', 'BEGIN{print -1 " " 2; print 1 " " (-1); print 2 - 1}', 'BEGIN{i=5;print i++ + ++i,i--,--i;print i^2;i^=2;i%=7;print i}', 'BEGIN{print (1,2) in a, 1 in a}', 'BEGIN { print length("héllo"), toupper("abc") }' if KIND != 'gawk' else '1',
    'BEGIN{for(;;){if(++n>3)break};print n;do n--;while(n>0);print n}', 'BEGIN { print substr("hello", 2, 100000) ; print 1==1 ? "t" : "f" }' if KIND == 'x' else '1', '{ print > "/dev/null" }', 'BEGIN { print sqrt(16), int(-3.7), exp(0), log(1), sin(0), cos(0), atan2(0, -1), exp(1), log(10) }', 'BEGIN{srand(5);srand(7);print srand(9)}' if KIND != 'mawk' else '1', '# comment\n{ print $1 # more\n}\n\nEND { print "x" }', '{\n  if ($2 > 28)\n    print "old"\n  else\n    print "young"\n}', '{ if (NR==1) print "a"; else print "b" }', 'BEGIN { a = "x"; b = a++ ; print a, b }', 'BEGIN { print 1,\n 2; x = 1 &&\n 0; print x }', '$1 ~ "^a"', 'BEGIN { r = "^b"; if ("bob" ~ r) print "ok" }', 'BEGIN { print "a\\tb\\\\c\\"d\\/e\\101" }', '{ sub(/$/, "!"); print; sub(/^/, ">"); print }', '{ gsub(/[a-z]+/, "<&>"); print; print $1 }', '{ $1 = 0.0; y = $2; $3 = y; $5 = x; print ($3 == "30.0"), !$1, ($5 == 0), !$3; $2 = "0"; print !$2 }', 'BEGIN { printf "%.30g %.25e %.0f %.0e %.1e %g\n", 0.1, 1/3, 2^80, 8.5, 1.25, 11327.25 }', 'BEGIN { printf "%.2s|%c|%c\n", "abc", "xyz", 65.7 }', 'BEGIN { getline; print "first", $1; getline x; print x, NR } { print NR, $1 }', '{ while ((getline line) > 0) n++; print n }', 'BEGIN { while ("echo a b c" | getline) print $2 }',
    'BEGIN{print 1/0}', 'BEGIN{print 1%0}', '{print $(-1)}', 'BEGIN{printf "%d %d\\n", 1}', 'BEGIN{print substr("a"}', 'BEGIN{x[1]=1; x=2}', 'BEGIN{f(1)}', '{print', 'BEGIN{print "abc}', 'BEGIN{if}', '/(/', 'BEGIN{getline x < "/nonexistent/f"; print (getline x < "/nonexistent/f")}', 'BEGIN{print > "/nonexistent/f"}', 'BEGIN{return 1}', 'function f(a){a=1}BEGIN{f[1]=2}')]
FIXED += [(a, [DATA, 'x y\nz\n'], False) for a in (['{print (FILENAME != ""), FNR, NR}'], ['FNR==NR{a[$1];next}{print ($1 in a)}'], ['END{print NR, FNR, $0}'], ['{nextfile}END{print NR}'], ['FNR==1{print "new"}'])]
FIXED += [(['-F' + f, '{print $1; print $2; print NF}'], ['a:b|c t.d  e,f\n:x\n::\n\n|\n'], False) for f in (':', '|', 't', '.', ' ', ',', '[:|]', '\\|', '::', '\\t')] + [(['-v', 'x=a\\nb', 'BEGIN{print x}'], [''], False), (['BEGIN{print ARGC, ARGV[1]}', 'q=1'], [], True), (['{print q}'], ['a\n'], False)]
FIXED += [([a], [DATA], False) for a in (
    'BEGIN{if(1)next}', 'END{next; print "x"}', '{break}', '{continue}', 'BEGIN{$0="abc"; if ($0 ~ x = "b") print "m", x}',
    'BEGIN{i=1;a[1]="aa";a[2]="aa"; gsub(/a/,"b",a[i++]); print i,a[1],a[2]}', 'BEGIN{$0="aa aa aa"; i=1; n=gsub(/a/,"b",$(i++)); print i,n; print}',
    'function f(){x="longer";return "r"} BEGIN{x="a"; x = x f(); print x; x = x "b" (x=1); print x}', 'function f(){for(x in q);return "r"} BEGIN{q["zz"]; x="a"; x = x f(); print x}', 'BEGIN{x="aaa"; x = x sub(/a/,"b",x); print x}',
    'function f(){sub(/\\n/,"b",RS)} NR==1{f()} {print}', 'function f(){return g()} function g(){x="longer";return "r"} function u(){x=""} BEGIN{x="a"; x = x f(); print x}')]
FIXED += [(['/a/{print;nextfile}'], ['a\nq\n', 'x\nb\n'], False)]
# Files large enough to be worked on in pieces.
KEYS = [''.join(f'k{i*m} x\n' for i in range(60_000)) for m in (1, 2)]
FIXED += [([a], KEYS, False) for a in ('FNR==NR{a[$1];next}($1 in a)', '!($1 in a){c++} {a[$1]} END{print c}', '$1 in s{print;next}{s[$1]}', 'function f(k){return k in a} FNR==NR{a[$1];next} f($1)')]
FIXED += [(['function f(){return "k1" in a} {a[$1]} END{exit f() + 2}'], KEYS[:1], False)]
APART = {'macOS': [], 'gawk': ['{print|"sort"}END{print "end"}', '-Ft'], 'mawk': ['{print|"sort"}END{print "end"}', '-Ft', 'BEGIN{print 1/0}', 'BEGIN{print 1%0}', '1e20', '2**3', 'd\\/e']}[KIND]
FIXED = [c for c in FIXED if not any(x in a for x in APART for a in c[0])]
# strftime, systime and mktime are mawk's and gawk's. The awk of macOS has none of them, so there Python says what is right.
def times():
    marks = ['', '', '', '-', '_', '0', '^', '05'] if KIND == 'gawk' or sys.platform != 'darwin' else ['']; out = []
    shape = lambda: ''.join(pick('', ' ', '/', 'T') + '%' + pick(*marks) + r.choice('aAbBcCdDeFgGHIjklmMpPrRsSTuUVwWxXyYzZ%') for _ in range(r.randint(1, 6)))
    when = lambda: pick(0, -1, 1425599621, 951782400, 1720000000.9, r.randrange(2 * 10**9), r.randrange(2 * 10**9), r.randrange(-10**9, 10**11))
    for _ in range(max(60, N // 10)):
        # For %s in UTC mawk gives the seconds of another moment, at which the local clock shows that time.
        t = when(); utc = pick('', '', ', 0', ', 1' if KIND == 'mawk' else ', 0'); form = shape(); form = form.replace('s', 'S') if utc == ', 1' else form; out.append(f'BEGIN{{print strftime("{form}", {t}{utc})}}')
        y, mo, d, h, mi, se = r.randrange(1950, 2100), pick(r.randint(1, 12), r.randint(-3, 15)), pick(r.randint(1, 28), r.randint(-9, 40)), r.randrange(24), r.randrange(60), r.randrange(60); out.append(f'BEGIN{{t = mktime("{y} {mo} {d} {h} {mi} {se}{pick("", "", " -1")}"); print t, strftime("%F %T", t)}}')
    return out + ['BEGIN{print systime() == int(systime()), (systime() > 1700000000) ? "now" : "then"}', 'BEGIN{print length(strftime("%F")), (strftime("%Y") > 2020) ? "now" : "then"}', 'BEGIN{print mktime("2015 03"), mktime("x"), mktime("")}', 'BEGIN{print strftime("%Y", "x")}', 'BEGIN{print strftime("%F", 5) + 1, 1 + strftime("%Y", 5)}', '{print strftime("%F", $2 * 86400)}', '{c[strftime("%Y", NR * 40000000)]++} END{for (k in c) print k, c[k]}', 'BEGIN{print systime(1)}', 'BEGIN{print strftime(1, 2, 3, 4)}', 'BEGIN{print strftime("%Q|%")}' if KIND == 'mawk' else '1'] + (['BEGIN{print length(strftime()), strftime("", 0)}'] if KIND == 'mawk' else [])
if KIND != 'macOS': FIXED += [([a], [DATA], False) for a in times()]
CASES = FIXED + [random_case(i) for i in range(N)]
ENV = {**os.environ, 'LC_ALL': 'C.UTF-8', 'TZ': 'America/New_York'}
def call(tool, i):
    a, data, piped = CASES[i]; names = []
    if not piped:
        for k, d in enumerate(data): names.append(f'{i}_{k}'); (T/names[-1]).write_text(d)
    try: p = subprocess.run([tool, *a, *names], input=data[0].encode() if piped and data else b'', capture_output=True, env=ENV, cwd=T, timeout=20)
    except subprocess.TimeoutExpired: return b'timeout', 0, b''
    out = p.stdout
    if KIND == 'macOS': out = re.sub(rb' *-?\b(0(\.0+)?(e\+00)?)(?![\d.])', rb'\1', out)
    if KIND == 'gawk': out = re.sub(rb'-?\d{31,}', lambda x: b'%.30g' % int(x[0]), out).replace(b'+inf', b'inf')
    if KIND != 'macOS' and ' in c)' in a[-1]: out = b'\n'.join(sorted(out.split(b'\n')))
    return out, p.returncode if p.returncode in (0, 3, 4) else 1, p.stderr
def ask(tool):
    with ThreadPoolExecutor(6) as ex: return list(ex.map(lambda i: call(tool, i), range(len(CASES))))
usual = ask(AWK); mine = ask(TOOL)
# mawk has no flag for UTC in mktime, and takes only a number for one. gawk takes what counts as true.
flags = subprocess.run([TOOL, '{print strftime("%H", 0, $1), mktime("1970 1 1 0 0 0", $1)} END{print mktime("1970 01 01 00 00 0000000001", 1), strftime("%H", 0, "x"), strftime("%H", 0, "")}'], input=b'0.0\n00\n-0\n1\nx\n', capture_output=True, env=ENV).stdout
if flags != b'19 18000\n' * 3 + b'00 0\n' * 2 + b'1 00 19\n': print('the flag for UTC', flags); sys.exit(1)
if KIND == 'macOS':
    import time; os.environ['TZ'] = 'America/New_York'; time.tzset(); wrong = 0
    for _ in range(200):
        t = r.randrange(2 * 10**9); shape = ' '.join('%' + r.choice('aAbBcCdDeFgGHIjklmMprRsSTuUVwWxXyYzZ') for _ in range(5)); p = subprocess.run([TOOL, f'BEGIN{{print strftime("{shape}", {t}); print strftime("{shape.replace("%Z", "").replace("%s", "")}", {t}, 1); print mktime(strftime("%Y %m %d %H %M %S", {t}, 1), 1)}}'], capture_output=True, env=ENV).stdout.decode()
        want = time.strftime(shape, time.localtime(t)) + '\n' + time.strftime(shape.replace('%Z', '').replace('%s', ''), time.gmtime(t)).replace('-0500', '+0000').replace('-0400', '+0000') + f'\n{t}\n'
        if p != want: wrong += 1; print('strftime', shape, t, repr(p), 'and Python', repr(want))
    print(f'600 times, {wrong} different from Python'); wrong and sys.exit(1)
# The awk of macOS stops at a character that it cut in two itself, with a message about towc or an illegal byte.
# mawk has room for no more than 8192 bytes in sprintf.
# When a program stops with an error, how much it had printed by then is nobody's promise.
bad = [i for i in range(len(CASES)) if usual[i][0] != b'timeout' and not any(x in usual[i][2] for x in (b'towc', b'illegal byte', b'limit exceeded', b'out of memory')) and mine[i][:2] != usual[i][:2] and not (mine[i][1] == usual[i][1] == 1)]
print(f'{len(CASES)} calls ({sum(len(c[1]) > 0 and len(c[1][0]) > 262_144 for c in CASES)} on large input), {sum(u[0] == b"timeout" for u in usual)} without an end, {len(bad)} different, reference {KIND} awk')
for i in bad[:int(os.environ.get('SHOW', 8))]:
    a, b = mine[i][0], usual[i][0]; k = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b))); k = max(0, k-60)
    print(CASES[i][0], [d[:120] for d in CASES[i][1]], f'\n  from byte {k}\n  gabawk', a[k:k+160], mine[i][1:], '\n  usual ', b[k:k+160], usual[i][1:])
sys.exit(bool(bad))
