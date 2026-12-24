#!/usr/bin/env python3
"""Scripts in `gsh` beside bash: output, status and files have to be equal, or gsh has to refuse before it runs anything."""
import os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
GSH = str(Path(__file__).resolve().parent.parent/'bin/gsh'); BASH = shutil.which('bash')
SAME = r'''
echo hi; echo "a  b"   c 'd "e"' f\ g
x=1; y="$x 2"; echo $y "$y" ${y} ${#y} ${z:-none} ${z-none} "${z:-a b}" '$x'
e=; echo "[${e:-x}]" "[${e-x}]" [$e] ["$e"]
a='1  2   3'; for i in $a; do echo "<$i>"; done; for i in "$a"; do echo "<$i>"; done
for i in 1 2 3; do if [ $i = 2 ]; then continue; fi; echo $i; done
i=0; while [ $i -lt 5 ]; do i=$((i+1)); [ $i -eq 3 ] && break; echo $i; done; echo end $i
i=3; until [ $i -eq 0 ]; do echo $i; i=$((i - 1)); done
false || echo or; true && echo and; false && echo no; echo $?
! true; echo $?; ! false; echo $?
printf 'c\nb\na\n' | sort | head -2
printf 'a b\nc d\n' | while read x y; do echo "$y-$x"; done
x=1; echo 2 | while read x; do echo in $x; done; echo out $x
printf '  a  b  \n' | while read -r l; do echo "[$l]"; done; printf '  a  b  \n' | while IFS= read -r l; do echo "[$l]"; done
printf 'no end' | while read l; do echo "[$l]"; done; printf 'no end' | { read l; echo "$? $l"; }
echo $(echo a; echo b) "$(echo a; echo b)"; x=$(false); echo $?; x=$(exit 3); echo $?
echo "$(echo "$(echo deep "a b")")"
(exit 4); echo $?; (cd /; pwd); pwd | wc -l | tr -d ' '
x=1; (x=2; echo $x); echo $x; { x=3; }; echo $x
echo one > f; echo two >> f; cat < f; cat f | wc -l | tr -d ' '; ls
ls nosuch 2>/dev/null; echo $?; ls nosuch > o 2>&1; wc -l < o | tr -d ' '; ls nosuch &> p; wc -l < p | tr -d ' '
{ echo a; echo b; } > f; cat f; for i in 1 2; do echo $i; done > g; cat g; if true; then echo x; fi >> g; cat g
touch a.txt b.txt c.md .h; echo *.txt; echo *; echo [ab]*; echo ?.md; echo no*; echo "*"; echo \*; x='*.md'; echo $x "$x"; echo .h*
mkdir -p d/e; touch d/1 d/e/2; echo d/*; echo */*; echo */e/*; echo d/*/; echo ./d/?
set -e; echo a; false; echo b
set -e; false || true; if false; then :; fi; ! true; echo still; (exit 3); echo no
set -e; x=$(false); echo no
set -eo pipefail; false | true; echo no
set -o pipefail; false | true; echo $?; (exit 3) ; true | false | true; echo $?
set -u; echo ${x:-ok}; echo $x; echo no
f=$((1+2*3)); echo $f $((f/2)) $((f%4)) $(( (1+2)*3 )) $((-7/2)) $((-7%3)) $((3>2)) $((2==3)) $((!0)) $((9223372036854775807+1)) $((nothing+1))
exit 7
echo a; exit 300; echo b
false; exit
nosuchcommand 2>/dev/null; echo $?; ./nofile 2>/dev/null; echo $?; touch n; ./n 2>/dev/null; echo $?
A=1 env | grep '^A='; echo "[$A]"; export B=2; env | grep '^B='; C=3; env | grep '^C='; export C; env | grep '^C='; unset B; env | grep '^B='; echo $?
echo ~ ~/x "~" a~; x=~; echo $x
set -- a 'b c' d; echo $# $1 "$2"; for i in "$@"; do echo "<$i>"; done; for i in $@; do echo "<$i>"; done; shift; echo $#; echo "$*"; for i; do echo $i; done
cd /; pwd; cd /usr; cd bin; pwd; cd ..; pwd; cd - ; cd /nosuch 2>/dev/null; echo $? $PWD
echo -n a; echo -e 'b\tc\n\\d\q'; echo -E 'a\tb'; echo -x -n; echo -ne 'x\cy'; echo z
# a comment
echo a#b # c
if [ -f nofile ]; then echo 1; elif [ -d . ]; then echo 2; else echo 3; fi
if false; then echo 1; fi; echo $?; while false; do :; done; echo $?; for i in; do echo $i; done; echo $?
for i in 1 2; do for j in a b; do [ $j = b ] && continue 2; echo $i$j; done; done; for i in 1 2; do for j in a b; do break 2; done; done; echo $i$j
[ "a b" = "a b" ] && echo eq; [ -z "" ] && echo z; [ -n "" ] || echo n; [ 3 -gt 2 -a 1 = 1 ] && echo and; [ ! -e x ] && echo not; test 1 -le 1 && echo le; [ a ]; echo $?; [ ]; echo $?
yes | head -3; seq 100000 | tail -1; seq 200000 | wc -l | tr -d ' '
echo "a\"b\\c\$d\e" 'a\b' "it's"; echo a"b"'c'$((1))d; echo "x
y"; echo a \
b
x='a"b'; echo $x; x="a   b"; echo $x; y=$x; echo "$y"; echo "[$(printf 'a\n\n\n')]"; echo ""; echo '' a "" b
echo 'é ü' | cat; x=é; echo ${#x} "$x"é; touch é.t; echo ?.t
echo a; echo b >&2; echo c 2>&1; { echo d >&2; } 2>&1; { echo e >&2; } 2>f; cat f
true; echo $?; x=5; echo $?; false; x=5; echo $?; false; echo $? $?; false; x=$?; echo $x
echo a | cat | cat | { cat; echo c; }
x=$(seq 1 40000); echo "$x" | wc -l | tr -d ' '; echo "$x" | tail -1; echo "$x" | true; echo $?; echo "$x" > f | cat; wc -l < f | tr -d ' '; echo a >&2 2>&1 | cat; nosuch 2>/dev/null | cat; echo a | echo b
x=1; x=2 | true; echo $x; cd / | true; pwd | wc -l | tr -d ' '; false | true; echo $?; true | false; echo $?; exit 3 | true; echo $?
cat nofile 2>/dev/null | wc -c | tr -d ' '; echo x | (read y; echo $y; exit 5); echo $?
exec echo gone; echo no
if ! grep -q zz /etc/hosts; then echo none; fi; find . -name '*.x' -exec echo {} \; ; echo {} {a} }x
ln -s /bin/ls mine; ./mine; mkdir r; touch r/f; ln -s r l; [ -d l ] && echo d; [ -f mine ] && echo f; ln -s nofile x; [ -e x ]; echo $?; echo */ */f; cd l; pwd; cd ..; pwd; sort --version >/dev/null; PATH=$PWD:$PATH; mine
seq 1 9 > f; { read a; read b; head -1; read c; echo $a $b "[$c]"; } < f; { read a; (read b; echo $b); read c; echo $c; cat; } < f; while read x; do echo "$x"; cat | wc -l; done < f
seq 1 9 > f; { read a; echo $(cat | head -1); } < f; { read a; read b < f; read c; echo $a $b $c; } < f; { read a; exec cat; } < f; read a < f; read b < f; echo $a $b; { read x | cat; read y; echo $y; } < f
x=$(echo "a  b"); echo "$x" $(echo 'c   d') "$(echo e; )" $(pwd | wc -l) "$(echo)" "[$(echo -n q)]"; echo $(echo $(echo a) b); y=$(echo x >&2) 2>/dev/null; echo $?; echo $(echo '*' | cat) "$(echo '*.none')"
x=' 5 '; echo $((x+1)) $((x)); [ 5 -eq 05 ]; echo $?; [ a -eq 1 ] 2>/dev/null; echo $?; [ -5 -lt 3 ] && echo y; x=[; echo $x a[ ; x=; [ "$x" = "" ] && echo empty; echo [
x=a.b; y=/p/q; echo $x/$y "$x$y" ${x}y $x-1 "$ a" a$ $; echo "cost: $5" x
> made; ls; : > two; ls; echo hi >nodir/x; echo $?
sh -c 'kill -9 $$'; echo $?; sh -c 'kill $$' 2>/dev/null; echo $?
n=0; for f in $(seq 1 50); do n=$((n + f)); done; echo $n; x=007; echo $x
'''
REFUSE = r'''
touch ran; f() { echo; }
touch ran; case x in x) echo;; esac
touch ran; cat <<E
touch ran; sleep 1 &
touch ran; x=(1 2)
touch ran; [[ a = a ]]
touch ran; echo {a,b} {1..3}
touch ran; echo ${x%y}
touch ran; echo `ls`
touch ran; echo $'a'
touch ran; x+=1
touch ran; echo $((x=3)) $((x++)) $((1&2))
touch ran; echo "a
touch ran; echo 'a
touch ran; if true; then echo a
touch ran; echo a |
touch ran; && echo
touch ran; done
touch ran; (echo a
touch ran; echo )
touch ran; for i in a; do echo $i; done | cat
touch ran; echo a | (cat; echo b) | cat
touch ran; cat <(ls)
touch ran; echo ~root
touch ran; IFS=: 
'''
def split(block):
    out, cur = [], ''
    for l in block.strip('\n').split('\n'):
        cur += l+'\n'
        if subprocess.run([BASH, '-n', '-c', cur], capture_output=True).returncode == 0 and not l.endswith('\\'): out.append(cur); cur = ''
    assert not cur, cur; return out
def go(shell, script, home):
    d = tempfile.mkdtemp(dir=home); cwd = os.path.join(d, 'w'); os.mkdir(cwd)
    p = subprocess.run([shell, '-c', script], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    files = {str(f.relative_to(cwd)): f.read_bytes() if f.is_file() else None for f in sorted(Path(cwd).rglob('*'))}
    return p.returncode, p.stdout.replace(cwd.encode(), b'CWD'), files, p.stderr
home = os.path.realpath(tempfile.mkdtemp()); jobs = split(SAME)
def one(s): return s, go(BASH, s, home), go(GSH, s, home)
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, jobs)); ref = list(ex.map(lambda s: (s, go(GSH, s, home)), [l for l in REFUSE.split('\n') if l]))
strip = lambda f: {k: (v if v is None or b'No such' not in v and b'no such' not in v else b'?') for k, v in f.items()}
bad = [(s, a, b) for s, a, b in res if a[0:2] != b[0:2] or strip(a[2]) != strip(b[2])]
ran = [(s, x) for s, x in ref if x[0] != 2 or 'ran' in x[2]]
print(subprocess.run([BASH, '--version'], capture_output=True, text=True).stdout.split('\n')[0]); print(f'{len(res)} scripts, {len(bad)} different; {len(ref)} refused, {len(ran)} not as they should')
for s, a, b in bad: print('---', s.strip(), '\n bash', a[:2], '\n gsh ', b[:2], b[3][:200], '' if strip(a[2]) == strip(b[2]) else (a[2], b[2]))
for s, x in ran: print('--- not refused:', s, x)
sys.exit(bool(bad or ran))
