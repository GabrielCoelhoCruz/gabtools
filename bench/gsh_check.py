#!/usr/bin/env python3
"""Scripts in `gsh` beside bash: output, status and files have to be equal, or gsh has to refuse before it runs anything.

gsh_check.py [SEED [K/N]]   K/N: only the Kth of N parts, so that several can run at the same time. Most of it needs bash 5."""
import atexit, os, random, re, shlex, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gsh_everyday
GSH = str(Path(__file__).resolve().parent.parent/'bin/gsh'); BASH = shutil.which('bash')
SAME = r'''
echo hi; echo "a  b"   c 'd "e"' f\ g
x='a1b22c333 [d] e-f'; for p in '[0-9]' '[!0-9]' '[[:digit:]]*' '?[0-9]' '*[0-9]' '[]]' '[a-c]*[1-3]' '[0-9][0-9]*[0-9]' '?*' '*?' '[a-c' 'b*3*[' '\[*\]'; do echo "[${x/$p/<>}] [${x//$p/_}] [${x/#$p/_}] [${x/%$p/_}] [${x#$p}] [${x##$p}] [${x%$p}] [${x%%$p}]"; done
x='aé1€b2'; for p in '[0-9]' '[!0-9]' '?[0-9]' '*[0-9]' '[é]*' '?*[0-9]'; do echo "[${x//$p/_}] [${x#$p}] [${x##$p}] [${x%$p}] [${x%%$p}]"; done; echo ${#x} ${x:1:2} ${x:3} ${x: -2:1}
x=abcdef; echo "[${x:0:2}] [${x:6}] [${x:7}] [${x:2:0}] [${x: -3:2}] [${x: -9}]"; set -- a 'b c' d e; shift; echo $# "$1"; shift 2; echo $# "$1"; shift 3; echo $? $#; shift; echo $? $#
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
{ echo a; echo b; } > f; cat f; echo "[$(< f)]" $(< nofile) $?; for i in 1 2; do echo $i; done > g; cat g; if true; then echo x; fi >> g; cat g
touch a.txt b.txt c.md .h; echo *.txt; echo *; echo [ab]*; echo ?.md; echo no*; echo "*"; echo \*; x='*.md'; echo $x "$x"; echo .h*
mkdir -p d/e; touch d/1 d/e/2; echo d/*; echo d//e/*; echo */*; echo */e/*; echo d/*/; echo ./d/?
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
touch ran; echo "a
touch ran; echo 'a
touch ran; echo `ls
touch ran; if true; then echo a
touch ran; echo a |
touch ran; && echo
touch ran; done
touch ran; (echo a
touch ran; echo )
touch ran; case x in x) echo
touch ran; case x in x echo;; esac
touch ran; f() { echo
touch ran; f() echo
touch ran; x=(1 2
touch ran; echo ${x
touch ran; echo ${x!}
touch ran; [[ a = ]]
touch ran; [[ a = b
touch ran; cat <(ls
touch ran; [[ a <(b) ]]
touch ran; echo 0> # f
touch ran; cat <<'E
touch ran; suspend
touch ran; enable -n echo
touch ran; bind -l
touch ran; compgen -F f
touch ran; complete -F f g
touch ran; compopt -o nospace
touch ran; history
touch ran; fc -l
touch ran; logout
touch ran; help echo
touch ran; shopt -s expand_aliases
touch ran; shopt -s extdebug
touch ran; set -k
touch ran; set -t
touch ran; set -v
touch ran; declare -t x
touch ran; trap 'echo' RTMIN
touch ran; echo a 70000> f
touch ran; echo a > /dev/tcp/localhost/1
touch ran; f() { cat <(enable -n echo); }
touch ran; for x in 1 2; do command complete -F f g; done
'''
# Scripts with an empty line between them, and ~~ for one inside. bash 3.2 can't run those in FIVE.
MORE = r'''
f() { echo "in $1 $# $*"; return 3; }; f a 'b c'; echo $? "$#"; f; echo $?

function g { local x=2 y; x=3; echo "$x[$y]"; h; echo $x; }; h() { echo "h sees $x"; x=9; }; x=1; g; echo $x

f() { x=5; local x=6; x=7; }; x=1; f; echo $x; f() { local IFS=:; set -- $1; echo $2; }; f a:b:c; v='a b'; set -- $v; echo $#

fib() { if [ $1 -lt 2 ]; then echo $1; else echo $(( $(fib $(($1-1))) + $(fib $(($1-2))) )); fi; }; fib 9

fac() { local n=$1; if [ $n -le 1 ]; then r=1; else fac $((n-1)); r=$((r*n)); fi; }; fac 15; echo $r

f() { while :; do for i in 1 2; do return; done; done; echo never; }; false; f; echo $?; f() { false; return; }; f; echo $?; f() { return 300; }; f; echo $?

f() { echo out; echo err >&2; } 2>&1; f | cat; f() (cd /; x=2; pwd); x=1; f; echo $x; pwd | wc -l | tr -d ' '; f() if true; then echo iff; fi; f

echo() { printf 'my %s\n' "$*"; }; echo a b; unset -f echo; echo c; f() { echo 1; }; f() { echo 2; }; f; unset -f f; f 2>/dev/null; echo $?

X=1 f 2>/dev/null; f() { echo "[$X]"; sh -c 'echo "<$X>"'; }; X=1 f; echo "[$X]"; X=2; X=3 f; echo $X

f() { shift; echo $1 "$@"; set -- z; echo $1; }; set -- p q; f a b c; echo $@; for i in 1 2 3; do f() { continue; }; [ $i = 2 ] && continue; echo $i; done

f() { for i; do echo "<$i>"; done; }; f; f '' a "b  c" '*'; f "$@"; f x"$@"y; set -- 1 '2 3' ''; f "$@"; f x"$@"y; f $@; f "$*" $*; f a${1}b"$2"c

for x in abc a.c 'a b' '' '*' '[x]' b 12 é; do case $x in abc) echo 1;; a.?) echo 2;; "a b") echo 3;; '') echo 4;; \*) echo 5;; \[*) echo 6;; [bc]|[0-9][0-9]) echo 7;; *) echo else;; esac; done

p='a*'; case abc in $p) echo pat;; esac; case abc in "$p") echo no;; *) echo quoted;; esac; case x in y) ;; esac; echo $?; case x in x) false;; esac; echo $?; case a in (a) echo paren; esac; case a in a|b) ;; *) echo; esac; echo $?

case "$(echo hi)" in h*) case in in in) echo in;; esac;; esac; x=if; case $x in if|then) echo word; echo two
;; # comment
~~
  fi) echo fi ;;
esac

while read x; do case $x in stop) break;; [!a-m]*) continue;; esac; echo $x; done <<E
apple
zebra
[x
mango
stop
kiwi
E

for c in a B 5 _ ' ' - . é; do case "$c" in [[:alpha:]]) echo -n A;; esac; case "$c" in [[:upper:][:digit:]]) echo -n U;; [![:space:]_]) echo -n N;; esac; echo .; done

cat <<E
x is $x ${x:-none} $(echo sub "q") $((1+2)) \$x \\ \q "quoted" 'single' `echo bt`
	tab
E
cat <<'E'
x is $x $(echo) \$x \\
E

cat <<-E
	one
		two
	E
cat <<A; echo between; cat <<"B B" | tr a-z A-Z
first
A
second $x
B B
echo done

x=$(cat <<E
in "sub" $((2*3))
E
); echo "$x"; if true; then cat <<E; fi
inner
E
cat <<E > f
to file
E
cat f; cat <<E
E
echo empty; cat <<E
a\
b
E

f() { cat <<E
arg $1
E
}; f 1; f 2; while read l; do echo "<$l>"; done <<E
a b
~~
  c
E
{ read a; cat; } <<E
one
two
E

read -r x <<< 'a\b'; echo "$x"; read x <<< 'a\b\\c'; echo "$x"; read x y <<< '  lead  trail  '; echo "[$x][$y]"; read <<< ' whole  line '; echo "[$REPLY]"; read x </dev/null; echo "$? [$x]"

sleep 0.05 & echo bg; wait; echo $?; (exit 3) & wait $!; echo $?; sh -c 'exit 5' & p=$!; wait $p; echo $?; true & a=$!; false & b=$!; wait $a; echo $?; wait $b; echo $?; wait 1 2>/dev/null; echo $?

{ sleep 0.05; echo late > f; } & [ -e f ] || echo notyet; wait; cat f; false && echo x & wait $!; echo $?; for i in 1 2 3; do (sleep 0.$i; echo $i) & done; wait; cat & wait; echo in

x=1; { x=2; echo $x; } & wait; echo $x; f() { echo "f $1"; }; f 1 & wait; f 2 | cat & wait; kill -0 $!  2>/dev/null; echo $?; sleep 5 & kill $!; wait $! 2>/dev/null; echo $?; sleep 5 & kill -9 $!; wait $! 2>/dev/null; echo $?

x=$(sleep 0.05 & echo hi); echo "$x"; x=$( (sleep 0.05; echo late) & echo hi); echo "$x"; x=$(sleep 3 >/dev/null 2>&1 & echo $!); kill $x; echo ${x:+pid}

for i in 1 2 3; do echo $i; done | cat; seq 5 | while read x; do echo "a$x"; done | tail -2; f() { cat; echo end; }; echo a | f | f | sort; { echo x; echo y; } | (read a; echo $a; cat) | cat; while :; do echo y; done | head -2; if true; then echo i; fi | cat

x=0; echo a | { read y; x=1; } | cat; echo $x; echo $? ; set -o pipefail; (exit 3) | (exit 4) | true; echo $?; { false; } | cat; echo $?; seq 100000 | { while read x; do :; done; echo $x; }

x=/usr/lib/a.tar.gz; echo ${x%.*} ${x%%.*} ${x#*/} ${x##*/} ${x%/*} ${x%%/*}- "${x%.gz}" ${x%zz} ${x#/usr} ${x##*[ae]} ${x%[a-z]*}; y='*.gz'; echo ${x%$y} "${x%"$y"}"; e=; echo "[${e%x}${nope##*}]"

x=abcdef; echo ${x:2} ${x:1:3} ${x:0:1} ${x: -2} ${x:(-3):2} ${x:9}- ${x:2:0}- ${x:1:${#x}} ${#x} "${x:4}"; i=1; echo ${x:i:i+1} ${x:$i:2}; e=; echo ${#e} ${#nope}; x=aéb; echo ${#x} ${x:1:1} ${x%b} ${x#a}; x='a b c'; echo "${x:1:3}" ${x:2:3}

x=y; y=val; echo ${!x}; set -- a b c d; echo ${1} ${@:2} ${@:2:2} ${*:3} ${#} ${#@} ${#1}; echo "${@:3}" "${1%a}x" "${@#a}"; set -- 1 2 3 4 5 6 7 8 9 10 11; echo $10 ${10} ${11} ${12-no}

IFS=:; x=a:b::c; echo $x; for i in $x; do echo "<$i>"; done; set -- $x; echo $# "$*"; IFS=; echo "$*" $x; IFS=' ,'; x='a , b,,c ,'; for i in $x; do echo "<$i>"; done; unset IFS; set -- a b; echo "$*"; x='p q'; set -- $x; echo $#

IFS=, read -r a b c <<< 'x,y z,w,v'; echo "$a|$b|$c"; echo "a:b" | while IFS=: read x y; do echo "$y$x"; done; IFS=: read a b <<< 'p:q:'; echo "$a|$b"; IFS=: read a b <<< 'p:q:r:'; echo "$a|$b"; IFS=: read a <<< 'p:'; echo "$a"; IFS=, read a b <<< ' x , y '; echo "[$a][$b]"; IFS=$'\n'; x=$'a b\nc'; for i in $x; do echo "<$i>"; done

i=5; echo $((i++)) $i $((++i)) $((i--)) $((--i)) $((i+=3)) $((i*=2)) $((i=7)) $((i/=2)) $((i%=2)) $((i<<=3)) $((i|=5)) $((i&=12)) $((i^=1)); echo $((2**10)) $((2**3**2)) $((-2**2)) $((7&3)) $((7|8)) $((5^1)) $((~5)) $((1<<4)) $((-16>>2)) $((1?2:3)) $((0?2:3)) $((1&&0)) $((0||2)) $((1,2)) $((!5))

((3>2)); echo $?; ((0)); echo $?; ((i=4,i+=1)); echo $i; for ((i=0;i<3;i++)); do echo $i; done; for ((;;)); do break; done; for ((i=0,j=9; i<j; i+=4, j--)) { echo $i $j; }; ((1/0)) 2>/dev/null; echo $?; while ((i-- > 5)); do echo w$i; done; if (( i == 4 )); then echo four; fi; echo $((0 && (x=1))) "$x"; ((n++)); echo $? $n

[[ a = a ]] && echo 1; [[ abc == a* ]] && echo 2; [[ abc == "a*" ]] || echo 3; [[ -z $nope && -n x ]] && echo 4; [[ a < b || a > b ]] && echo 5; [[ ! a = b ]] && echo 6; [[ ( a = b || 1 -eq 1 ) && x ]] && echo 7; [[ 5 -gt 3 ]]; echo $?; [[ $nope ]]; echo $?; x='a b'; [[ $x = 'a b' ]] && echo 8; [[ $x == *\ * ]] && echo 9; [[ a != b ]] && echo 10; [[ -d / && -e / && ! -f / ]] && echo 11; i=3; [[ i -eq 3 && i+1 -eq 4 ]] && echo 12

[[ foo123 =~ ^([a-z]+)([0-9]+)$ ]] && echo ${BASH_REMATCH[0]} ${BASH_REMATCH[1]} ${BASH_REMATCH[2]} ${#BASH_REMATCH[@]}; re='b+'; [[ abbbc =~ $re ]] && echo $BASH_REMATCH; [[ a.c =~ a\.c ]] && echo dot; [[ abc =~ a\.c ]] || echo nodot; [[ 'a+' =~ "a+" ]] && echo lit; [[ aa =~ "a+" ]] || echo litno; [[ x =~ y ]]; echo $? ${#BASH_REMATCH[@]}; [[ "a b" =~ a[[:space:]]b ]] && echo sp; [[ ab =~ (x)?b ]] && echo "[${BASH_REMATCH[1]}]"; [[ abab =~ ^(ab|cd){2}$ ]] && echo rep; [[ 2024-01-02 =~ ([0-9]{4})-([0-9]{2}) ]] && echo ${BASH_REMATCH[2]}

a=(x 'y z' w); echo ${a[0]} "${a[1]}" ${#a[@]} ${a[@]} $a ${#a[1]}; for i in "${a[@]}"; do echo "<$i>"; done; for i in ${a[@]}; do echo "<$i>"; done; echo "${a[*]}" ${!a[@]}; a+=(q r); a[7]=s; echo ${#a[@]} ${!a[@]}; unset 'a[1]'; echo "${a[@]}" "${a[1]-gone}"; a=(); echo ${#a[@]} "[${a[@]}]"; for i in "${a[@]}"; do echo no; done

a=($(echo 1 2 3) "4 5" {6,7}); echo ${#a[@]} ${a[3]}; i=2; echo ${a[i]} ${a[$i]} ${a[i+1]} ${a[$((i-1))]}; a[i]=X; a[0]+=Y; echo ${a[@]}; echo ${a[@]:1:2} "${a[@]:4}"; echo ${a[@]/X/Z} ${a[@]%1Y}; b=("${a[@]}"); b[1]=changed; echo ${a[1]} ${b[1]}; IFS=,; echo "${a[*]}"; echo $((a[1]+1)); ((a[1]++)); echo ${a[1]}; a=([3]=c [1]=a b); echo ${!a[@]} ${a[@]}

a=(
  one   # comment
  "two 2"
~~
  three
); echo ${#a[@]} ${a[1]}; f() { local -a l=(1 2); l+=(3); echo ${l[@]}; local x=(a b); echo ${x[1]}; }; f; echo ${#l[@]}; read -r -a w <<< "p q  r"; echo ${#w[@]} ${w[2]}; s=x; s+=y; s+=z; echo $s; n=1; n+=1; echo $n; a=(1); a=2; echo ${a[@]}; ls=(*); echo ${#ls[@]}; unset a; echo ${#a[@]}

trap 'echo bye $?' EXIT; echo hi; (exit 4)

trap 'echo bye; exit 7' EXIT; exit 3

trap 'echo one' EXIT; trap 'echo two' EXIT; (echo sub); (trap 'echo subtrap' EXIT; echo in); x=$(trap 'echo cap' EXIT; echo v); echo $x; trap - EXIT; echo end

t=$(mktemp -d ./tXXXX); trap "rm -rf $t" EXIT; [ -d $t ] && echo made; set -e; false; echo no

f() { echo cleanup $1; }; trap 'f 1' EXIT; f() { echo later $1; }; set -u; echo $nope; echo no

trap 'echo got' TERM; kill -TERM $$; echo after; trap '' TERM; kill $$; echo ignored; trap - TERM; trap 'echo int' INT; kill -INT $$; echo $?; trap 'echo hup; exit 2' HUP; kill -s HUP $$; echo no

trap 'echo exit' EXIT; kill $$; echo no

trap 'echo t; exit 9' TERM; (sleep 0.1; kill $$) & sleep 0.3; echo no

trap 'echo t' TERM; (sleep 0.1; kill $$) & sleep 5 & wait $!; echo $?; kill $!; echo end

set -e; f() { false; echo in; }; f || echo or; if f; then echo yes; fi; f && echo and; ! f; { false && true; }; echo go; f; echo no

set -e; x=1; [ $x = 2 ] && echo no; echo a; for i in 1; do false || true; done; while false; do :; done; case a in a) ;; esac; (false); echo no

set -e; ((0)) || echo z; true | false | true; echo p; false | true; set -o pipefail; false | true; echo no

set +e; false; echo a; set -o errexit; set +o errexit; false; echo b; set -o nounset; set +u; echo "[$z]"; set -eu; set +eu; false; echo "$z" c; set -f; echo *; set +f

set -u; a=(1); echo ${a[0]} ${b:-x} ${b+y} $#; echo ${#a[@]}; f() { echo $1; }; f; echo no

printf '%s\n' a 'b c' ''; printf '%d %i\n' 5 -7 0x1f 010 "'a"; printf '%5s|%-5s|%05d|%+d|% d|%x|%X|%o|%#x|%c|%%\n' ab cd 42 5 6 255 255 8 255 hello; printf '%s %s\n' a b c; printf 'no args\n'; printf '%s'; echo "[$?]"; printf '%.2s|%.0s|%*s|%-*s|%.*s\n' abc x 5 r 4 l 2 xyz

printf '%.2f %f %.0f %5.1f|%-8.3f|%08.2f %+.1f\n' 3.14159 2 2.5 9.95 1 -3.14159 0.05; printf '%.2f\n' 1.005 2.675 1e3 .5 5. -0.001; printf '%e %g %G\n' 12345.678 0.0001 1e10; printf '%.3f\n' ''; printf '%.1f\n' abc 2>/dev/null; echo $?; printf '%.10f\n' 0.1 123456789.123456789

while getopts 'ab:c' o -a -b val -cx rest; do echo "$o [$OPTARG] $OPTIND"; done; f() { local OPTIND=1 o; while getopts ':x:y' o; do case $o in x) echo "x=$OPTARG";; y) echo y;; \?) echo "bad $OPTARG";; :) echo "needs $OPTARG";; esac; done; shift $((OPTIND-1)); echo "rest $*"; }; f -yx1 -z a b; f -x; f -y -- -x; f plain -y

set -- -v -o out file; while getopts vo:h opt; do case "$opt" in v) V=1;; o) O=$OPTARG;; *) echo use;; esac; done; shift $((OPTIND - 1)); echo $V $O $1; OPTIND=1; getopts q z -q; echo $z $?; getopts q z -r 2>/dev/null; echo $z $?; OPTIND=1; getopts a z x; echo $z $? $OPTIND; OPTIND=1; getopts b: z -b 2>/dev/null; echo "$z $? [$OPTARG]"

echo `echo a` "`echo "b c"`" `echo \`echo nested\``; echo $'a\tb\'c\x41\n' "$'x'"; echo a\
b; x='a
b'; echo "$x" $x; command -v echo; command -v nosuch; echo $?; command echo hi; type=5; echo $type; f() { :; }; command -v f

export A='x y' B; B=2; sh -c 'echo "$A" $B'; y='p q'; export C=$y; sh -c 'echo "$C"'; readonly R=5; echo $R; f() { local a=$y b="$y"; echo "$a|$b"; }; f; unset A; sh -c 'echo "[$A]"'; f() { export L=1; }; f; sh -c 'echo $L'; PATH=$PATH:/nope; echo ${PATH##*:}

x=1; y=$(x=2; echo $x); echo $x $y; y=$(f() { echo inner; }; f); echo $y; f 2>/dev/null; echo $?; (cd /; x=5; set -- a b; f() { :; }); echo $x $#; y=$(cd /; pwd); echo $y; pwd | wc -l | tr -d ' '; y=$(echo $((x++)) ${q:=7}); echo $y $x "[$q]"; z=$(exit 3); echo $?; f() { x=3; (x=4; g; echo $x); echo $x; }; g() { local x=8; x=9; }; f; echo $x

echo $(for i in 1 2; do echo $i; done; ls /nosuch 2>/dev/null; echo $?) "$(printf 'a\n\n')" "$(cat <<< hs)" $(echo a | tr a b; echo c >&2) 2>/dev/null; x=$(seq 3; echo end); echo "$x"; x=$(echo a; (echo b); { echo c; } ; f() { echo d; }; f; sh -c 'echo e'; echo f); echo "$x"

if [ 1 -eq 1 ] && { true; } || false; then echo t; fi; { echo a; echo b >&2; } 2>&1 | sort; ! { true; }; echo $?; (exit 1) || (exit 2); echo $?; true && { false; } ; echo $?; for i in a b; do echo $i; done > f; while read x; do echo "$x$x"; done < f > g; cat g; if read x < f; then echo $x; fi; until [ -n "$u" ]; do u=1; done; echo $u

x=~; [ "$x" = "$HOME" ] && echo home; P=~/a:~/b; [ "$P" = "$HOME/a:$HOME/b" ] && echo both; echo a=~ | cut -c1-3; x="~"; echo $x; cd ~ && [ "$PWD" = "$HOME" ] && echo there; cd - >/dev/null; echo "$OLDPWD" | wc -l | tr -d ' '

a=1 b=2 c=$((a+1)); echo $a $b $c; a=5 b=$a; echo $b; a=1; a=2 echo $a; x= y=3; echo "[$x]$y"; f() { echo $#; }; f "" '' $nope "$nope"; x=(1 2); f "${x[@]}" "${x[*]}"; if false; then :; elif true; then echo elif; else echo no; fi

x='a\*b'; echo "$x" $x; echo "\a" '\a' \a; echo "a'b" 'a"b' "a\"b" a\'b; echo "$(echo "a\"b")" "${x:-"q}"}"; echo a"$(echo ")")"b $(echo '(' ) $((1+(2))); echo "tail\\"; echo '#no' a#b; echo \# "#"; # end'''
MORE += r'''

s=; for i in 1 2 3; do s="${s}ab"; s=$s-$i; s="$s$s"; done; echo $s; s="$s "x'y'; echo "$s"; n=5; n="${n}1"; echo $((n+1)) $n; (s="$s in"; echo "$s"); echo "$s"; f() { local s=$s; s="$s f"; echo "$s"; }; f; echo "$s"; x=$(s="$s sub"; echo "$s"); echo "$x|$s"

a=(x y); a="$a z"; echo "${a[@]}"; export E=1; E="${E}2"; sh -c 'echo $E'; IFS="$IFS:"; v=a:b; echo $v; unset IFS; u="$u$u"; echo "[$u]"; s=a; s="$s$(echo $s; s=q)"; echo $s; s="$s$((t=3))$t"; echo $s; s="$s${nope:=z}$nope"; echo $s; s=b; s="$s$(exit 3)"; echo $? $s

set -u; s="$s x"; echo no

readonly s=1; s="${s}2"; echo no

seq 9 | { read a; cat | head -3; echo $a; }; seq 9 | { read a; read b; (read c; echo $c); read d; echo $a $b $d; cat; }; seq 9 | { read a; x=$(cat); echo "$a|" $x; }; seq 9 | { read a; exec cat; }; seq 9 | (read a; read b; sed 1d); seq 5 | { "$SELF" -c 'read x; read y; echo $x$y'; cat; }

seq 30000 | { n=0; while read x; do n=$((n+1)); if [ $n = 20000 ]; then break; fi; done; echo $n $x; head -c 12; echo; read y; echo ${#y}; }; seq 30000 | { while read x && [ $x -lt 12345 ]; do :; done; cat | wc -l | tr -d ' '; }; x=$(seq 20000); echo ${x} | { read a b; echo $a ${#b}; }; echo "$x" | { read a; read b < /dev/null; read c; echo "$a [$b] $c"; }

x=$(sh -c 'sleep 0.1; echo late' & echo first); echo "$x"; f() { sh -c "echo $1" & wait; }; f q; for i in 1 2 3 4; do /usr/bin/true & done; wait; echo $?; sh -c 'cat; echo $?' & wait; (sh -c 'exit 4' & wait $!; echo $?); trap 'echo bye' EXIT; sh -c 'echo child' & wait

for i in 1 2 3 4 5 6; do for r in 'a+' '^b' 'c$' '(x)(y)?' '[0-9]+'; do [[ aab$i-xc =~ $r ]] && echo "$i $r ${#BASH_REMATCH[@]} ${BASH_REMATCH[0]}"; done; done; for i in {1..40}; do [[ k$i =~ ^k$i$ ]] || echo bad; done; [[ k1 =~ ^k(1)$ ]] && echo ${BASH_REMATCH[1]}; ([[ ab =~ b ]] && echo $BASH_REMATCH); echo $BASH_REMATCH

p='a*'; for x in abc xbc 'a*' ''; do [[ $x == $p ]] && echo "1 $x"; [[ $x == "$p" ]] && echo "2 $x"; [[ $x != a* ]] && echo "3 $x"; [[ $x == a* && $x != *c ]] && echo "4 $x"; [[ $x = ${p}c ]] && echo "5 $x"; [[ "$x" == [ax]?[!d] ]] && echo "6 $x"; [[ $x == *$p* ]] && echo "7 $x"; done; for i in 1 10 5; do [[ i -gt 4 ]] && echo big$i; [[ $i -lt 7 ]] && echo less$i; [[ $i < 5 ]] && echo before$i; done

a[5]=f; a[2]=c; a[9]=j; a[3]=d; echo ${!a[@]} ${#a[@]} "${a[@]}" "${a[0]-none}" "${a[4]-none}"; unset 'a[9]'; a+=(g); echo ${!a[@]}; unset 'a[3]' 'a[2]'; echo ${!a[@]} "${a[@]:5:1}" "${a[@]:0:2}" "${a[@]: -1}"; for ((i=100; i>0; i-=7)); do a[i]=$i; done; echo ${!a[@]} ${#a[@]}; echo ${a[@]:20:3}; b=("${a[@]}"); echo ${!b[@]}; a[100000]=far; a[50]=mid; a[7]=q; echo ${!a[@]} ${#a[@]}; unset 'a[100000]'; a+=(end); echo ${!a[@]}; a[2]+=z; a[3]+=y; echo ${a[2]} ${a[3]}; (a[1]=sub; echo ${!a[@]}); echo ${!a[@]}

for ((i=2; i<=200; i++)); do if [[ -z ${s[i]} ]]; then echo -n "$i "; for ((j=i*i; j<=200; j+=i)); do s[j]=1; done; fi; done; echo ${#s[@]}; a=(1 2 3); unset 'a[2]'; a+=(4); echo ${!a[@]} ${a[@]}; unset 'a[0]'; echo $a "${a[@]/#/p}" ${#a[@]}; a=(); echo ${#a[@]}; a[3]=x; unset 'a[3]'; echo ${#a[@]}; a+=(k); echo ${!a[@]}

outer() { inner() { echo "inner $1"; }; cat <<E
here $1 $(inner sub)
E
inner $1; outer() { echo "new outer $1"; }; echo still; }; outer 1; outer 2; inner 3; f() { f() { echo second; }; echo first; }; f; f; g() { [ $1 = 0 ] && return; echo $1; g $(($1-1)); }; g 3; (g() { echo changed; }; g); g 1; c='g'; $c 2; unset -f g; g 2>/dev/null; echo $?

x="a b"; y=c; echo pre$x"$x"$y 'q'"$x"'q' $y$y ${y}d "$y"'$y' $x$y; z=~/$y; echo ${z##*/}; e=; echo a$e b "$e" $e c; w='*'; echo "$w" x"$w"; : $x word 'a b'; if :; then :; fi; done=1; echo $done; echo if then fi do done { } [[ ]]; thenx=2 finish=3; echo $thenx $finish; echo done; 'if' 2>/dev/null; echo $?

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; seq 20000 | sh -c 'exec 3<&0; "$SELF" w <&3 >o1 & "$SELF" w <&3 >o2 & wait'; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; seq 20000 | sh -c 'exec 3<&0; for i in 1 2 3 4; do "$SELF" w <&3 >o$i & done; wait'; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; mkfifo p; seq 20000 > p & sh -c 'exec 3<p; "$SELF" w <&3 >o1 & "$SELF" w <&3 >o2 & wait'; wait; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*; rm p

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; seq 20000 | { read -r a; echo $a > o0; sh -c 'exec 3<&0; cat <&3 >o1 &'; while read -r a || [ -n "$a" ]; do echo "$a"; done > o2; sleep 0.3; }; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

seq 60 | { read a; (read b; echo $b); x=$(read c; echo $c; (read d; echo $d)); echo $x; f() { read "$1"; }; f e; f g; echo $e $g; if read h && [ $h = 8 ]; then echo yes; fi; until read i; do :; done; while read j; do [ $j = 20 ] && break; done; echo $i $j; echo in | { read k; echo $k; }; read l; sh -c 'read m; echo $m'; read n; read o; echo $l $n $o; { read q; echo $q; } < /dev/null; (exec cat | head -1) > /dev/null; }; seq 9 | (trap 'read t; echo t$t' EXIT; read a; echo $a); seq 9 | { (trap 'read t; echo t$t' EXIT; read a; echo $a); read b; echo $b; }

seq 2000 | { n=0; while read a; do n=$((n+1)); [ $n = 700 ] && break; done; f() { cat | wc -l | tr -d ' '; }; echo $a; read a; echo $a; f; }; seq 2000 | { read a; seq 3 | { read b; read c; echo $b $c; }; read d; echo $a $d; echo x | { (read e; echo $e) | cat; }; read g; echo $g; cat | tail -1; }; seq 3000 | (while read a; do echo $a; done) | { while read a; do b=$a; done; echo $b; }

x=1; f() { (local x=2; echo $x); echo $x; y=$(local x=3; echo $x); echo $y $x; }; f; echo $x; g() { local x=5; (local x=2; x=3; echo $x); (x=9; echo $x); echo $x; }; g; echo $x

mkdir -p real/sub real/other; ln -s real/sub l; cd l/../other; (cd /; :); /bin/pwd; echo "$PWD"; echo $(cd /; pwd); cd ..; /bin/pwd

{ trap 'echo bye' EXIT; sleep 1; } & p=$!; sleep 0.3; kill $p; wait $p; echo $?; { trap 'echo bye' EXIT; while :; do sleep 0.1; done; } & p=$!; sleep 0.3; kill -HUP $p; wait $p; echo $?

( trap 'echo got; exit 9' TERM; while :; do sleep 0.1; done ) & p=$!; sleep 0.4; kill $p; wait $p; echo $?; ( trap 'echo bye' EXIT; sleep 1 ) & p=$!; sleep 0.3; kill $p; wait $p; echo $?; x=1; (x=2; exit 3) & wait $!; echo $? $x

x=$(set -u; ((nope+1)); echo after); echo "$?[$x]"; ((1/0)); echo $?; ( ((1/0)); echo on )

(trap 'echo cleanup' EXIT; echo body) > out & wait $!; cat out; (trap 'echo no' EXIT; echo x) > /no/such/out & wait $!; echo $?; (( $(set -u; echo 1; echo "$missing") / 0 )); echo survived

mkfifo ff; for t in ff /dev/null .; do [[ -p $t ]] && echo p $t; [[ -c $t ]] && echo c $t; [[ -b $t ]] && echo b $t; [[ -S $t ]] && echo S $t; [ -p $t ] && echo pipe; done; rm ff

[ +-5 -eq -5 ]; echo $?; [ +5 -eq 5 ]; echo $?; x=; kill -9 $x || echo failed; sh -c 'exit 127' & wait $!; echo $?; x=$(< /no/such/file) || echo failed

re='[[:alpha:](]'; [[ a =~ $re ]]; echo ${#BASH_REMATCH[@]}; re='([[:digit:]]+)[])](x)'; [[ '12]x' =~ $re ]]; echo ${#BASH_REMATCH[@]} ${BASH_REMATCH[2]}
'''
# The same for bash 5 only: what 3.2 doesn't have, and scripts in which it has a bug.
FIVE = r'''
echo f{_.._}.t f{_..c} x{1..2..3} {a..a} {4..4}y a{b}c {1..1}{2..2}; mkdir -p target; cd nonexistent/../target; echo $?; cd target/../target/..; echo $?; pwd | sed 's/.*\///' | wc -l | tr -d ' '; a[9]=first; a[10]=last; echo "${a[-1]} ${a[-2]}"

seq 20000 | { while read -r a || [ -n "$a" ]; do echo "$a"; done > o1 & while read -r a || [ -n "$a" ]; do echo "$a"; done > o2; wait; }; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; seq 20000 | { n=0; while read -r a || [ -n "$a" ]; do echo "$a"; n=$((n+1)); [ $n = 50 ] && { "$SELF" w > o2 & }; [ $n = 90 ] && { cat > o3 & }; done > o1; wait; }; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do echo "$a"; done' > w; seq 20000 | { read -r a; echo $a > o0; "$SELF" w & while read -r a || [ -n "$a" ]; do echo "$a"; done > o2; wait; } > o1; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

seq 20000 | { echo x | { read b; true; }; f() { while read -r a || [ -n "$a" ]; do echo "$a"; done; }; (f > o1 & f > o2; wait); x=$(f & f; wait); echo "$x" > o3; }; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

(echo a; sleep 0.2; echo b; sleep 0.2; printf c) | { while read x; do echo "<$x>"; done; echo "[$x]"; }; (echo one; sleep 0.3; echo two) | { read x; echo $x; cat; }; printf 'a\0b\nc\\\nd\n' | { read x; echo $x; read y; echo $y; read z; echo $?; }; seq 4 | while read x; do seq 3 | { read y; echo $x$y; cat >/dev/null; }; done

seq 6 | { read a; { read b; echo $b; } < /etc/hosts >/dev/null; read c; echo $a $c; f() { read z; echo "f$z"; }; f; f; for i in 1; do read q; echo $q; done; }; seq 3 | { read a; echo x | { read b; echo $b; }; read c; echo $a $c; }; seq 3 | { read a; true & wait; read b; echo $a $b; }; seq 5 | { read a; cat & wait; read b; echo $b; }

i=0; true $((i+=1)) & wait $!; echo $? $i; true $((i++)) & wait; echo $i; nosuch 2>/dev/null & wait $!; echo $?; ./nofile 2>/dev/null & wait $!; echo $?; sh -c 'exit 7' & sh -c 'exit 8' & wait $!; echo $?; A=5 sh -c 'echo $A' & wait; echo "[$A]"; echo z | { cat & wait; echo k; cat; }; sh -c 'kill -INT $$; echo alive' & wait $!; echo $?; sleep 3 & kill $!; wait $! 2>/dev/null; echo $?

cat <<< "a  b $x"; x='c   d'; cat <<< $x; cat <<<'$x'; read a b <<< "1 2 3"; echo "$a|$b"; tr a b <<< a$(echo a); wc -c <<< '' | tr -d ' '

x=aXbXc; echo ${x/X/-} ${x//X/-} ${x/X} ${x//X} ${x/#a/-} ${x/%c/-} ${x/#X/-} ${x//[a-b]/<>} ${x/X*/.} ${x//\//.} ${x/b/$x} "${x//X/ }"; p=/a/b/c; echo ${p//\//:} ${p/\/a/z} "${p//"/"/|}"; x='a*b'; echo "${x/\*/+}" "${x/'*'/+}" "${x/*/+}"; x=aaa; echo ${x/a/b} ${x//aa/b} ${x//a*/z}

echo ${a:=5} $a ${a:+set} ${b:+set}- ${b+set}- ${a+set}; e=; echo ${e:=x} $e; e=; echo "[${e=x}]" "[${e+set}]" "[${e:+set}]"; echo "${n:-a b}" ${n:-"a  b" c} ${n:-$(echo sub)} "${n:-"in q"}" "${n:-'sq'}" ${n:-'s q'}; (echo ${n:?gone} 2>/dev/null; echo no); echo $?; x=1; echo ${x:?no}

echo {a,b} {1..5} {5..1} {a..e} x{1,2}y {1..10..3} {01..03} {a,b}{1,2} {a,{b,c}} {a} {} {a,} pre{,x} "{a,b}" {a,b}"q r" '{'a,b} \{a,b} {1..x} {a b,c}

x=5; echo {$x,b} ${x}{1,2} {1..$x} a{b,c}d{e,f}g {-2..2} {3..-1..2} {,}; for i in {1..3}; do echo -n $i,; done; echo; y={a,b}; echo $y; touch {p,q}.z; echo {p,q}.* {p,r}*; mkdir -p d/{x,y}/z; echo d/*/*; echo {a..c}{1..2} {{1..2},z}

echo $((0x1F)) $((010)) $((2#101)) $((16#ff)) $((36#z)) $((64#_)); x=1+2; echo $((x*2)) $(($x*2)); x=y; y=4; echo $((x+1)); echo $(( (1+2) * (3-4) )) $((1<2&&2<3)) $((3>=3)) $((1!=1)); x=; echo $((x+1)) $((${#y}+1)) $((${y:-3}+$(echo 2))) $(( "$y" + 1 )); set -- 4 5; echo $(($1*$2)); a=-3; echo $((5-$a)) $((5-a)) $((-a)) $((- -a))

touch a; ln -s nofile l; [[ -f a && -L l && ! -e l && ! -s a ]] && echo 1; echo x > b; touch -t 200001010000 a; [[ b -nt a && a -ot b ]] && echo 2; [[ -r a && -w a && ! -x a ]] && echo 3; [ -L l ] && [ -r a ] && [ ! -x a ] && echo 4; [ a == a ] && echo 5; [ b -nt a ] && echo 6; [ ! a = b ] && echo 7; [ ! "" ] && echo 8; [ -h l ]; echo $?; [ '(' a ')' ]; echo $?; [ -t 0 ]; echo $?; [ a b ] 2>/dev/null; echo $?; [ -v PATH ] && echo v; [ -n ]; echo $?

set -e; f() { return 2; }; if ! f; then echo neg; fi; x=$(f) || echo caught; local=1; x=$(f; echo no2); echo "$x"; [[ a = b ]]; echo no

printf 'a\tb\\n\x41\101\n'; printf '%b|%s\n' 'a\tb\0101\n' 'a\tb'; printf '%s-' 1 2 3; echo; printf '%d\n' abc 2>/dev/null; echo $?; printf '%d\n' 3x 2>/dev/null; echo $?; printf '%u %d\n' 5; printf -- '-%s\n' x; printf '%b' 'x\cy' z; echo; printf '%5d|%-5d|%.3d|%5.3d|\n' 1 2 3 4; printf '%x\n' -1; printf '\\\"\a\n' | od -c | head -1

echo a > f; echo b >| f; cat f; echo c &>> f; cat f; { echo o; echo e >&2; } > f 2>&1; cat f; { echo o; echo e >&2; } 2>&1 > f | cat; echo x 1>&2 2>/dev/null; cat < f > g; cat g; ls /nosuch 2> f; [ -s f ] && echo s; echo a >f b; cat f; > f; wc -c < f | tr -d ' '; echo "to $(echo x > h; cat h)"

declare -A m; m[a]=1; m["b c"]=2; k=z; m[$k]=3; echo ${m[a]} "${m[b c]}" ${m[z]} ${#m[@]} "[${m[none]}]"; m[a]+=x; echo ${m[a]}; unset 'm[a]'; echo ${#m[@]} ${m[a]-gone}; [[ -v m[z] ]] && echo has; [[ -n ${m[z]} ]] && echo set

declare -A m=([one]=1 [two]=2 [three]=3 [four]=4 [five]=5); echo ${!m[@]}; echo ${m[@]}; for k in "${!m[@]}"; do echo "$k=${m[$k]}"; done; m=([x]=y); echo ${!m[@]}

declare -A n; for w in a b a c a b; do ((n[$w]++)); done; echo ${n[a]} ${n[b]} ${n[c]}; for w in x x; do n[$w]=$((${n[$w]:-0}+1)); done; echo ${n[x]} $((n[a]+n[x])); f() { local -A q=([k]=v); echo ${q[k]}; }; f; echo ${#q[@]}

declare -A big; for i in {1..60}; do big[key$i]=$i; done; echo ${!big[@]}; echo ${big[@]}; unset 'big[key7]'; big[key7]=again; echo ${!big[@]}

x=hello; echo ${x^} ${x^^} ${x^^[eo]}; x=HELLO; echo ${x,} ${x,,} ${x,,[EL]}; x='éa'; echo ${x^^} ${x^}; a=(one two); echo ${a[@]^} ${a[@]^^}; x=; echo "[${x^^}]"

x=abcdef; echo ${x:1:-1} ${x: -3:-1} ${x:0:-5}; a=(1 2 3 4); echo ${a[-1]} ${a[@]: -2}; a[-1]=z; echo ${a[@]}; unset 'a[-1]'; echo ${a[@]}

printf -v x '%03d' 7; echo $x; printf '%q\n' 'a b' "it's" plain ''; printf -v 'a[1]' q; echo ${a[1]}; [[ -v x ]] && echo v; [[ -v nope ]] || echo nv; echo {01..10..3} {a..i..4}

x='a.b.c'; echo ${x//./&&} "${x//./"&"}" ${x/b/[&]}; r='<&>'; echo ${x//b/$r} "${x//b/"$r"}"; f() { echo a; } >&2; f 2>&1; echo a &>> f; cat f; case x in x) echo 1;& y) echo 2;; z) echo 3;; esac; case x in x) echo 1;;& y) echo 2;; ?) echo 3;; esac

true | false | true; echo ${PIPESTATUS[@]}; (exit 3); echo ${PIPESTATUS[0]}; set -u; a=(); echo "[${a[@]}]" ${#a[@]}; echo $'\u00e9'

wait; f() { local -r c=1; declare d=2; declare -g e=3; echo $c $d; }; f; echo "[$d]" $e; declare -r z=9; echo $z; declare -a arr=(1 2); echo ${#arr[@]}; declare w=5; echo $w; typeset v=6; echo $v

(echo ${n:?gone}) 2>/dev/null; echo $?; (set -u; echo $n) 2>/dev/null; echo $?; x=$(echo ${n:?gone}) 2>/dev/null; echo $?; echo ${n:?x} | cat; echo $?

false; for x in 1 2; do echo $?; done; false; for x in; do :; done; echo $?; for x in a $(exit 3); do echo $?; done; false; case x in x) echo $?;; esac; false; case x in y) ;; esac; echo $?; false; case x in x) ;; esac; echo $?; false; case x in x) ;;& x) echo $?;; esac; case x in x) false;;& x) ;; esac; echo $?; false; for ((i=0;i<2;i++)); do echo $?; done; false; for ((;0;)); do :; done; echo $?; false; for ((;;)); do echo $?; break; done

readonly r=1; r=2 true; echo $?; unset r; echo $?; export r=5; echo $?; echo $r

f() { return 3; }; f && echo a || echo b; f; echo $?; if f; then echo x; else echo $?; fi; while f; do :; done; echo $?

f() { local x=1; g; }; g() { x=2; h; }; h() { echo $x; unset x; echo ${x-un}; }; x=0; f; echo $x

echo a > "x y"; cat x\ y "x y"; f='x y'; cat "$f"; cat < "$f"; echo b >> "$f"; wc -l < "$f"; echo c > $f 2>/dev/null; echo $?; > e; [ -s e ] || echo empty; cat nofile 2>&1 >/dev/null | wc -l; ls nofile 2> err || echo $?; echo 2>&1 a; echo 1 > f1 2 > f2; cat f2; wc -c < f1

for i in a=~ ~; do echo $i; done | sed "s#$HOME#H#g"; echo a=b=~ a+=~ "a"=~ | sed "s#$HOME#H#g"; export Z=~:~/x; echo $Z | sed "s#$HOME#H#g"; x=a:~; echo $x | sed "s#$HOME#H#g"

[[ $'a\nb' =~ a.b ]] && echo 1; [[ aXb =~ X ]] && echo "${BASH_REMATCH[0]}"; r='([^=]+)=(.*)'; [[ 'k=v=w' =~ $r ]] && echo "${BASH_REMATCH[1]}|${BASH_REMATCH[2]}"; [[ '' =~ ^$ ]] && echo e; [[ 'x y' =~ ^x\ y$ ]] && echo g; [[ 1.2.3 =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)$ ]] && echo ${BASH_REMATCH[@]:1}; [[ aé =~ (.)$ ]] && echo ${BASH_REMATCH[1]}

i=0; a=(); a[i++]=x; a[i++]=y; echo ${a[@]} $i; echo ${a[i-1]} ${a[-2]}; a[${#a[@]}]=z; echo ${a[2]}; b[3]=q; echo ${#b[@]} ${!b[@]}; c=([2]=a b [0]=c); echo ${!c[@]} ${c[@]}; c[1]+=w; echo ${c[1]}; d=(${a[@]/#/p}); echo ${d[@]}; echo ${a[@]/%/s}; e=("${a[@]:1}"); echo ${e[@]}; echo "${a[@]^}"

echo "$*" $* "$@" x; f() { echo $#; }; f "$@"; f "$@"x; f "$*"; f $*; f ""$@; f "" "$@"; f "${@:-d}"; f ${1+"$@"}; f ${1:-a b}; f "${1:-a b}"; f ${1:-"a b"}; x=; f $x"" ; f ''$x; f $x

f() { local x=1; (unset x; echo "[$x]"); echo $x; g() { unset x; echo "[$x]"; x=new; }; g; echo $x; }; x=0; f; echo $x

x=1; f() { x=2; }; (f; echo $x); echo $x; f; echo $x; f | cat; echo $(f; echo $x) $x; g() { local x=5; (x=6; echo $x); echo $x; h=$(x=7; echo $x); echo $h $x; }; g; echo $x

x=a; (x=b; (x=c; echo $x); echo $x); echo $x; y=$(x=1; echo $(x=2; echo $x) $x); echo $y $x; set -- 1 2; (set -- 3; echo $#); echo $#; (cd /; pwd); [ "$PWD" = "$(pwd)" ] && echo same; (exit 3) || (echo $?; exit 4) || echo $?

trap 'echo 1' HUP; (kill -HUP $$; sleep 0.05); echo 2; f() { kill -HUP $$; echo 3; }; f; x=$(kill -HUP $$; echo 4); echo $x

{ trap 'echo child; exit 9' TERM; while :; do sleep 0.02; done; } & sleep 0.2; kill $!; wait $!; echo $?

a=("x y" z); f() { echo $#; }; f ${a[@]}; f "${a[@]}"; f "${a[*]}"; f ${a[*]}; f "p${a[@]}s"; IFS=; f ${a[@]}; f ${a[*]}; unset IFS; b="${a[@]}"; f "$b"; b=${a[*]}; echo $b; for i in "${a[@]/x/q}"; do echo "$i"; done; set -- "${a[@]}"; echo $#; echo "${@/z/w}"; echo "${@:1:1}"; echo ${#@}

IFS=x; n=1x2; echo $n $((1+1)); echo ${#n}; IFS=1; echo $((11+1)) $((10+2)); m=212; echo $m; [ $((10+2)) -eq 12 ] 2>/dev/null; echo $?; unset IFS; printf '%s\n' "$(IFS=,; a=(1 2 3); echo "${a[*]}")"

OPTIND=1; while getopts "ab:" o -ab x -b y z; do echo $o $OPTARG $OPTIND; done; echo $OPTIND; f() { OPTIND=1; while getopts "x:v" o "$@"; do echo "$o=$OPTARG"; done; shift $((OPTIND-1)); echo "$@"; }; f -v -x 1 -- -a b; f -xval c; f -vx; f; while getopts a o; do echo no; done; echo $o

set -e; ! (exit 3); echo a; if ! (exit 2); then echo b; fi; while ! true; do :; done; { (exit 5); } || echo c; f() { (exit 6); echo x; }; f && echo d; x=$( (exit 7); echo y); echo $x; f; echo no
'''
# Texts that only exist while the script runs, <( ) and `wait -n`. For bash 5 only: 3.2 counts lines and ends differently.
LATE = r'''
false; eval; echo $?; false; eval ''; echo $?; false; eval '# c'; echo $?; false; eval 'echo $?'; eval -- echo x; eval -x 2>/dev/null; echo $?; eval 'if' 2>/dev/null; echo $?; eval 'echo a; )' 2>/dev/null | cat | wc -l | tr -d ' '; eval "echo a" "b;" echo c

echo $LINENO
eval echo "\$LINENO
" "
"
eval 'echo $LINENO
echo $LINENO'; eval \
 'echo $LINENO'
f() { eval '
echo $LINENO'; }; f; eval 'g() {
 echo $LINENO
}'; g; if true; then
  x=$(eval 'echo $LINENO'); fi; echo $x $LINENO

eval 'f() { echo "$1 $x"; }'; x=1; f a; eval 'x=2; f b'; f() { echo old; eval 'f() { echo new; }'; f; }; f; f; eval "eval \"eval 'echo deep'\""; e=eval; $e 'echo late'; command eval 'echo c'; eval 'a() { b; }'; eval 'b() { echo b1; }'; a; eval 'b() { echo b2; }'; a; unset -f b; a 2>/dev/null; echo $?

f() { eval 'local y=1; echo $y; return 5'; echo no; }; f; echo "$? [$y]"; for i in 1 2 3; do eval "[ $i = 2 ] && continue; echo $i"; done; for i in 1 2; do for j in 1 2; do eval 'break 2'; done; echo no; done; echo $i $j; eval break 2>/dev/null; echo $?; (eval 'exit 4'; echo no); echo $?; eval 'exit 3'; echo no

x=1 eval 'echo $x; x=2; echo $x'; echo "[$x]"; f() { x=1 eval 'local x=3 y=4; echo $x'; echo "[$x][$y]"; }; f; v=a:b:c; IFS=: eval 'l=($v)'; echo ${#l[@]}; IFS=: eval 'set -- $v'; echo $#; echo "$*"; A=5 eval 'sh -c "echo \$A"'; echo "[$A]"

eval 'cat | tr a b' <<< aaa; eval 'echo e >&2' 2>/dev/null; eval 'echo x; echo y >&2' > f 2>&1; cat f; { eval 'read a; read b'; read c; echo $a $b $c; } < <(seq 5); seq 5 | eval 'read a; cat'; eval 'echo p' | tr p q; x=$(eval 'echo in; exit 3'); echo "$? $x"; eval 'sleep 0.1; echo behind' & wait; eval 'false & wait $!'; echo $?

if eval 'false; echo on'; then echo y; fi; eval 'false || true'; ! eval false; echo $?; set -e; eval 'false && true'; echo after; eval 'false' || echo or; f() { eval 'false; echo in f'; }; f || echo no; if command eval 'false; echo t'; then echo y; fi; eval 'echo last; false; echo no'; echo no

set -e; eval 'if' 2>/dev/null; echo no

set -e; . ./none 2>/dev/null || echo caught; . ./none 2>/dev/null; echo no

set -u; eval 'echo ${a:-d}'; eval 'echo $nope' 2>/dev/null; echo no

set -o pipefail; eval 'false | true'; echo $?; set +o pipefail; eval 'set -o pipefail'; false | true; echo $?; eval 'set -f'; echo *; eval 'set -e'; false; echo no

trap 'echo bye' EXIT; eval 'trap "echo ev; exit 6" EXIT'; trap 'eval "echo usr"; x=1' HUP; eval 'kill -HUP $$'; echo "$x"; (eval 'trap "echo sub" EXIT'; echo in); eval 'exit 2'

eval 'cat <<E
a $((1+1)) $(echo b)
E
cat <<"E"
$x
E
'; f=$(eval 'g() { cat <<E
arg $1
E
}; g 1'); echo "$f"; eval 'h() { cat <<E
later $1
E
}'; h 2; h 3

false | true; eval 'echo ${PIPESTATUS[@]}'; eval 'false | true | false'; echo ${PIPESTATUS[@]}; true | false | true; eval 'echo "${PIPESTATUS[1]}"'

n=0; f() { n=$((n+1)); [ $n -lt 300 ] && eval f; }; f; echo $n; for i in 1 2 3; do eval "v_$i=$((i*i))"; eval "echo \$v_$i"; eval "g$i() { echo g$i \$1; }"; done; g1 a; g3 b; eval 'declare -A m; m[k]=v; l=(1 2 3)'; echo ${m[k]} ${#l[@]}; eval 'readonly r=1'; (r=2) 2>/dev/null; echo $?; x='$y'; y=z; eval "echo $x"; eval echo '$x'; eval echo \$x

printf 'echo "$# $1 ${0##*/}" | tr -d gbahs; shift; return 3\necho no\n' > r; . ./r; echo $?; set -- a b c; . ./r; echo $? $#; . ./r x y; echo $? $# $1; source ./r z; echo $? $#; f() { . ./r; echo "$? $#"; . ./r q; echo "$? $# $1"; }; f 1 2 3; echo $#; echo 'return' > e; false; . ./e; echo $?; : > e; false; . ./e; echo $?; (exit 5); . -- ./e; echo $?

echo 'set -- X Y; echo $#' > s; set -- 1 2 3; . ./s; echo $# $1; set -- 1 2 3; . ./s q; echo $# $1; f() { . ./s q; echo $# $1; }; f 1 2 3; echo 'g' > b; g() { set -- z; }; set -- 1 2 3; . ./b q; echo $# $1; echo '. ./s; echo $1' > n; . ./n q; echo $# $1; (. ./s q); set -- 1 2 3; echo ':' > c; . ./c p; echo $#; h() { :; }; echo '. ./s; h' > m; . ./m q; echo $# $1; echo '. ./s; . ./c' > o; . ./o q; echo $# $1; echo '. ./s r' > i; . ./i q; echo $# $1

for w in ./none /tmp ''; do . $w 2>/dev/null; echo $?; done; . -x 2>/dev/null; echo $?; mkdir d; echo 'echo path $1' > d/pf; echo 'echo cwd' > nopath; echo 'echo not me' > pf; PATH=$PWD/d:$PATH; . pf 1; . nopath; source pf; . nofile 2>/dev/null; echo $?; printf 'echo a\nif\n' > bad; . ./bad >/dev/null 2>&1; echo $?; printf 'echo no end' > ne; . ./ne; printf 'x="a\0b"\n' > z; . ./z; echo $x

echo 'echo "[${BASH_SOURCE[@]}] ${#BASH_SOURCE[@]}"; [[ "${BASH_SOURCE[0]}" == "$0" ]] && echo main || echo sourced; (return 0 2>/dev/null) && echo so; g() { echo "g ${BASH_SOURCE[@]}"; }; g' > lib; . ./lib; g; f() { g; . ./lib; echo "f ${BASH_SOURCE[@]}"; }; f; eval 'h() { echo "h $BASH_SOURCE"; g; }; h'; echo "[${BASH_SOURCE[0]}]"; printf '. ./lib\ng\nh() { g; }; h\necho "${BASH_SOURCE[0]} $BASH_SOURCE"\n' > main; "$SELF" main; mkdir q; cp lib q; (cd q; . lib; x=$(. ./lib); echo "$x"); echo ${#BASH_SOURCE[@]}

echo 'echo "${BASH_SOURCE[@]}"; k() { echo "k ${BASH_SOURCE[@]}"; }' > a; printf 'f() { g; eval "echo \\${#BASH_""SOURCE[@]}"; }\ng() { [ $n ] && . ./a; :; }\nf; n=1; f; k; f\n' > m; "$SELF" m; (f() { x=$(. ./a); echo "$x"; . ./a; k; }; f; k)

(return 0 2>/dev/null) && echo so; return 2>/dev/null; echo $?; return 5 2>/dev/null; echo $?; f() { (return 3); echo $?; return 4; }; f; echo $?; echo 'f() { return 7; }; f; echo $?; return 2' > r; . ./r; echo $?; for i in 1 2; do . ./r > /dev/null; done; echo $?

echo 'break; echo no' > b; for i in 1 2; do . ./b; echo no; done; echo $i; echo 'echo c; continue; echo no' > c; for i in 1 2; do . ./c; echo no; done; echo 'exit 7' > x; (. ./x; echo no); echo $?; f() { echo 'local l=5; m=6' > l; . ./l; echo $l $m; }; f; echo "[$l] $m"; echo 'x=1; y=$(echo $x); export Z=9' > v; . ./v; echo $x $y; sh -c 'echo $Z'; echo '. ./x' > w; . ./w; echo no

echo 'read v; echo "got $v"' > s; . ./s < <(echo in); echo piped | . ./s; . ./s <<E
here
E
source /dev/stdin <<< 'echo stdin $x; y=1'; echo $y; echo 'echo piped2' | source /dev/stdin; . <(echo 'echo sub; z=3'); echo $z; . <(declare_f() { echo 'k() { echo kk; }'; }; declare_f); k; . ./s < f 2>/dev/null; echo $?; . ./s <<< x > o; cat o; echo 'echo $LINENO
f() { echo $LINENO; }
f' > l; . ./l; . ./l

echo <(true) <(true) >(true) a<(true)b 5<(true); echo "<(x)" ${x:-<(true)} "${x:-<(true)}" '<(x)' \<\(x\); x=<(echo hi); echo $x; cat $x 2>/dev/null; echo $?; a=(<(true) <(true)); echo ${a[@]}; case <(true) in /dev/fd/*) echo m;; esac; echo <(true)<(true); echo <(true){a,b} | tr -d 0-9; IFS=/; echo <(true); set -- <(true); echo $#

cat <(echo a) <(echo b); cat <(echo a) - <<< b; paste -d, <(seq 3) <(seq 4 6) <(seq 7 9); diff <(printf '1\n2\n') <(printf '1\n3\n'); echo $?; cat < <(echo c); cat 0< <(echo zero); cat <(cat <(cat <(echo deep))); cat <(echo {a,b}) <(f() { echo fn; }; f) <(case y in y) echo cy;; esac) <(cat <<E
doc
E
); [ -e <(true) ] && echo e; [[ -p <(true) ]] && echo p; comm -12 <(sort <<< 'b
a') <(printf 'a\nc\n'); echo $(cat <(echo cap) | tr a b); head -n1 <(yes)

while read x; do echo "l $x"; done < <(seq 3); echo "[$x]"; n=0; while IFS=: read -r u v; do n=$((n+v)); w=$u; done < <(printf 'a:2\nb:4\n'); echo $n $w; while read x; do [ $x = 3 ] && break; read y; echo $x $y; done < <(seq 9); read y < <(echo q; echo r); echo $y; { read a; cat; } < <(seq 3); { read a; (read b; echo $b); head -n1; } < <(seq 3); while read x; do while read y; do echo $x$y; done < <(seq 2); done < <(seq 2); if grep -q 2 <(seq 3); then echo has; fi

f() { cat $1; cat $2; echo $#; }; f <(echo a) <(echo b); g() { while read l; do echo "$1:$l"; done < "$2"; }; g x <(seq 2); g y <(seq 2) | cat; h() { f <(echo i) $1; }; h <(echo o); for i in <(echo 1) <(echo 2); do cat $i; done; f() { local v=<(echo L); cat $v 2>/dev/null; echo $?; }; f; "$SELF" -c 'cat "$1" "$2"; cat < "$1"; echo $?' x <(echo s) <(echo t); sh -c 'cat $0' <(echo sh); "$SELF" -c '/bin/echo "$1"' x /dev/fd/9; echo 'echo "from $1"' > w; "$SELF" <(cat w) a; (cat <(echo sub)); cat <(echo bg) & wait

echo z > >(cat); wait; echo a | tee >(sed s/a/b/ > o1) >(sed s/a/c/ > o2) | cat; sleep 0.2; cat o1 o2; { echo out; echo err >&2; } > >(sed s/^/O/ > o3) 2> >(sed s/^/E/ > o4); wait; sleep 0.1; cat o3 o4; x=$(echo hi > >(sleep 0.1; cat)); echo "[$x]"; x=$({ cat <(echo e >&2); } 2>&1); echo "[$x]"; (exit 9) > >(cat); echo $?; seq 5 > >(while read x; do s=$s$x; done; echo $s > o5); wait; sleep 0.1; cat o5; f() { cat; }; echo fn > >(f); wait; sleep 0.1; echo hi | tee >(cat > o6) | tr h H; sleep 0.1; cat o6

cat <(exit 3); echo $?; wait $!; echo $?; p=$!; cat <(true); [ $p = $! ] && echo same || echo other; sleep 0.05 & q=$!; [ $q = $! ] && echo same; (exit 4) & cat <(exit 5); r=$!; wait $r; echo $?; wait $r; echo $?; wait; echo $?; wait $r 2>/dev/null; echo $?; : <(sleep 0.3; echo t > tt); wait; ls tt; : <(sleep 0.3; echo u > uu); sleep 0 & wait; ls uu; x=$(cat <(exit 6); wait $!; echo $?); echo $x

set -e; cat <(false; echo no); echo go; set -o pipefail; cat <(exit 4) | cat; echo on; cat <(trap 'echo t' EXIT; echo b); trap 'echo main' EXIT; cat <(echo c); x=1; cat <(x=2; set -- q; cd /; echo $x); echo $x $#; cat <(return 3 2>/dev/null; echo r); cat <(echo a | cat | cat; exit 1; echo no); cat <(set +e; false; echo y); : <(sleep 3); echo quick

set -e; if cat <(false; echo a); then :; fi; cat <(false; echo b) || true; ! cat <(false; echo c); f() { cat <(false; echo d); }; f || true; if cat < <(false; echo no); then :; fi; if { (false; echo e) & wait; }; then :; fi; W='while read a; do echo $a; done < <(false; echo w)'; if eval "$W"; then :; fi; eval "g() { $W; }; g" || :; if g; then :; fi; eval "$W"; if eval 'eval "$W"; cat < <(false; echo x)'; then :; fi; cat <(false; echo no) && echo f; echo 'cat <(false; echo g); false; echo h' > s; if . ./s; then echo i; fi; (. ./s; echo no); echo no

(sleep 0.3; exit 2) & (sleep 0.05; exit 1) & wait -n; echo $?; wait -n; echo $?; wait -n; echo $?; (exit 3) & p=$!; (exit 4) & q=$!; wait -n $q; echo $?; wait $p; echo $?; wait -n; echo $?; wait $q; echo $?; wait -n $p; echo $?; wait; echo $?; wait -n 1 2>/dev/null; echo $?; (exit 5) & wait -n 1 $! 2>/dev/null; echo $?; (exit 6) & p=$!; wait $p; wait -n; echo $?

(exit 3) & p=$!; wait -n -p v; echo $?; [ $v = $p ] && echo ok; wait -n -p v; echo "$? [${v-unset}]"; (exit 4) & wait -p v $!; echo $?; [ $v = $! ] && echo ok; wait -p v; echo "$? [${v-unset}]"; (exit 1) & wait -npv; echo ${v:+set}; wait -f; echo $?; v=1; wait -p v 1 2>/dev/null; echo "$? [${v-u}]"; (exit 2) & (exit 3) & wait -fnp 'v' $!; echo $?; wait -- $!; echo $?

trap 'echo T' TERM; (sleep 0.2; kill -TERM $$; sleep 0.2) & p=$!; sleep 0.8 & wait -n; echo $?; wait -n; echo $?; wait -n; echo $?; wait -n; echo $?

: <(sleep 0.1; exit 3); wait -n; echo $?; (sleep 0.2; exit 5) & wait -n; echo $?; : <(exit 7); wait -n $! 2>/dev/null; echo $?; sleep 0.2 | { (exit 2) & wait -n; echo $?; }; (true & wait -n; echo $?); true & (wait -n; echo $?)

f() { (exit 6) & wait -n; }; f; echo $?; r=0; for i in 1 2 3 4 5 6; do (exit $i) & done; while wait -n; s=$?; [ $s != 127 ]; do r=$((r+s)); done; echo $r; n=0; for i in 1 2 3 4 5 6 7 8; do [ $n -ge 3 ] && { wait -n; n=$((n-1)); }; { sleep 0.0$i; echo $i >> jobs; } & n=$((n+1)); done; wait; sort jobs | tr -d '\n'; rm jobs

cat <(exit 7); p=$!; cat <(exit 3); q=$!; cat <(exit 4); wait $p; echo $?; wait $q; echo $?; wait $p; echo $?; true & p=$!; wait -p x $p 1 2>/dev/null; echo "$? ${x-unset}"; wait -p x 1 $p 2>/dev/null; [ "$x" = $p ] && echo ok

sleep 0.05 & p=$!; sleep 0.2; sleep 0.1 & q=$!; wait -np a; [ "$a" = $p ] && echo p; wait -np a; [ "$a" = $q ] && echo q; wait -n; echo $?

echo 'echo "[${PIPESTATUS[@]}]"' > rs; echo 'x=$?; echo "[${PIPESTATUS[@]}] $x"' > rs2; true | false; . ./rs; false; . ./rs; true | false | true; { . ./rs; }; true | false; if . ./rs; then :; fi; false | true; x=1; . ./rs; echo

echo 'echo "[${PIPESTATUS[@]}]"' > rs; true | false; eval '. ./rs'

echo 'echo "[${PIPESTATUS[@]}]"' > rs; false | true; for i in 1; do . ./rs; done

echo 'echo "[${PIPESTATUS[@]}]"' > rs; true | false; f() { . ./rs; }; f; false; . ./rs

echo 'echo "[${PIPESTATUS[@]}]"' > rs; ! false; . ./rs

echo 'echo "[${PIPESTATUS[@]}]"' > rs; false | true; [[ a = a ]]; . ./rs

echo 'x=$?; echo "[${PIPESTATUS[@]}] $x"' > rs; true | false; . ./rs

echo 'echo "[${PIPESTATUS[@]}]"' > rs; false; ( . ./rs ); echo a | cat; . ./rs

echo a
command eval 'echo $LINENO
echo $LINENO'
command \
 eval 'echo $LINENO'; command -- eval 'echo $LINENO'; command echo b; command printf '%s\n' c; echo 'read x; echo "$x"' > f; command . ./f <<< d; echo() { command echo "[$1]"; }; echo e
'''
# What bash runs and gsh doesn't know, in a text that only exists by then. Nothing of that text may run and nothing behind it.
LATE_REFUSED = ["eval 'touch no; enable -n echo'", "eval 'touch no; f() { shopt -s extdebug; }'", "x='complete -F f g'; eval \"touch no; $x\"", "eval 'touch no; bind -l' || :", "echo 'touch no; history' > ran2; . ./ran2", "echo 'touch no; echo a 70000> f' > ran2; source ./ran2 a b", ". <(echo 'touch no; set -k')", "f() { eval \"eval 'touch no; compgen -C ls'\"; }; f", "eval 'touch no; cat <(help echo)'", "eval 'touch no; command shopt -s expand_aliases'", "echo 'touch no; command -- enable echo' > ran2; . ./ran2", "(eval 'enable() { :; }'); eval 'touch no; enable echo'", "eval 'enable() { :; }'; unset -f enable; eval 'touch no; enable echo'"]
# Input from a pipe that others read as well: whatever the shell doesn't use has to be there for the next one, and nobody
# may get what somebody else got.
SHARED = r'''
false; :; echo $?; false; true; echo $?; false || true; echo $?; set -e; ! :; echo $?; : > f; ls; x=5 :; echo "[$x]"; if :; then echo y; fi; while true; do break; done; true | false || :; echo $?; true() { echo mine; return 3; }; true || echo $?; unset -f true; true; echo $?; :() { echo colon; }; :; echo ${PIPESTATUS[0]}

x=$(sh -c '(sleep 0.2; echo late) & echo first'); echo "$x"; x=$(sh -c 'echo out; echo err >&2' 2>&1); echo "$x"; x=$(sh -c 'echo out; echo err >&2' 2>/dev/null); echo "$x"; x=$(nosuch 2>/dev/null); echo "$?[$x]"; x=$(sh -c 'printf "a\n\n\n"; exit 3'); echo "$?[$x]"; x=$(seq 50000); echo ${#x}; x=$(A=5 sh -c 'echo $A'); echo $x; x=$(sh -c 'echo in' > f); echo "[$x]$(cat f)"; x=$(echo $(sh -c 'echo deep') $(cat f)); echo $x; x=$(sh -c "echo $(sh -c 'echo one') two"); echo $x; seq 3 | { x=$(cat); echo $x; }; f() { sh -c 'echo prog'; echo more; }; x=$(f); echo $x; set -e; x=$(false); echo no

x='a  b *c'; for i in $x 'q r'$x"s"; do echo "<$i>"; done; x=$(printf ' a\tb\n\nc '); for i in $x; do echo "<$i>"; done; set -- p$x $x; echo $# "$1" "$2" "$5"; y='e\f g'; for i in $x$x $y; do echo "<$i>"; done; for i in $(seq 3)4; do echo $i; done; IFS=:; for i in $x a:b; do echo "<$i>"; done

printf 'a\nb\nc\n' | "$SELF" -c 'read x; head -n 1; read y; echo "$x|$y"'; seq 9 | "$SELF" -c 'read x; sh -c "read y; echo \$y"; read z; echo $x $z; (read q; echo $q); w=$(read v; echo $v); echo $w; cat'

seq 9 | { "$SELF" -c 'read x; echo $x'; "$SELF" -c 'read x; read y; echo $x$y'; cat; }; seq 9 | { "$SELF" -c 'while read x; do [ $x = 4 ] && exit 3; done'; echo $?; cat; }; seq 9 | { "$SELF" -c 'while read x; do [ $x = 4 ] && break; done; read y; echo $x $y'; cat; }

seq 9 | "$SELF" -c 'while read x; do cat; echo "[$x]"; done'; seq 9 | "$SELF" -c 'while read x; do sh -c "read y; echo \$y"; done; echo $x'; seq 9 | "$SELF" -c 'while read x; do y=$(head -c 2); echo "$x[$y]"; done'; seq 9 | "$SELF" -c 'while read x; do while read y; do [ $y = 5 ] && break; done; echo $x $y; done'

seq 2000 | "$SELF" -c 'n=0; while read x; do n=$((n+1)); [ $n = 700 ] && break; done; echo $n $x; read y; echo $y; cat | wc -l | tr -d " "'; seq 9 | "$SELF" -c 'f() { while read x; do if [ $x = 3 ]; then return 5; fi; done; }; f; echo $? $x; cat'

seq 5 | "$SELF" -c 'while read x; do s=$s$x; done; read y; echo "$? [$s] [$y]"; cat'; seq 5 | { "$SELF" -c 'while read x; do s=$s$x; done; echo $s'; cat; echo end; }; seq 30000 | "$SELF" -c 'n=0; while read x; do n=$((n+1)); case $x in *9) m=$((m+1));; esac; done; echo $n $m $x'

printf '1\n2\n3x\n4\n5\n' | { "$SELF" -c 'n=0; while read x; do n=$((n+x)); done; echo $n' 2>/dev/null; echo $?; cat; }; printf '1\n0\n3\n4\n' | { "$SELF" -c 'n=0; while read x; do n=$((6/x)); done; echo $n' 2>/dev/null; echo $?; cat; }

seq 5 | { "$SELF" -c 'set -u; while read x; do y=$nope; done' 2>/dev/null; echo $?; cat; }; seq 5 | { "$SELF" -c 'set -e; while read x; do [ $x != 2 ]; done'; echo $?; cat; }; seq 5 | { "$SELF" -c 'readonly n=1; while read x; do n=2; done' 2>/dev/null; echo $?; cat; }; seq 5 | { "$SELF" -c 'n=1x; while read x; do n=$((n+1)); done' 2>/dev/null; echo $?; cat; }

seq 5 | { "$SELF" -c 'while read x && [ $x -lt 3 ]; do n=$x; done; echo $n'; cat; }; seq 5 | { "$SELF" -c 'until read x; do :; done; echo $x'; cat; }; seq 5 | { "$SELF" -c 'while ! read x; do :; done; echo $x'; cat; }; seq 5 | { "$SELF" -c 'while read x < /etc/hosts; do break; done; echo done'; cat; }; seq 5 | { "$SELF" -c 'read() { return 1; }; while read x; do :; done; echo own'; cat; }

seq 5 | { "$SELF" -c 'trap "exit 4" USR1; while read x; do n=$x; done; echo $n'; cat; }; seq 5 | "$SELF" -c 'trap "read z; echo last \$z" EXIT; while read x; do [ $x = 2 ] && break; done; echo $x'; seq 5 | "$SELF" -c 'while read x; do n=$x; done & wait; cat; echo $n'; seq 5 | "$SELF" -c 'x=$(while read a; do b=$b$a; done; echo $b); echo $x; cat'

printf 'a b\\\nc d\n  e\\ f  g \n\n*\n\0z\0\nlast' > in; for l in 'read a b' 'read -r a b' 'IFS= read -r a' 'IFS=b read a b' 'read -a l' 'read' 'read -r a || [ -n "$a" ]' 'read a || [[ -n $a ]]'; do cat in | "$SELF" -c 'while '"$l"'; do s="$s<$a|$b|$REPLY|${l[0]}>"; done; echo "$s[$a]"'; done

seq 20000 | tr -d '\n' > long; { cat long; echo; cat long; } | "$SELF" -c 'while read -r a || [ -n "$a" ]; do n="$n ${#a}"; done; echo $n'; { echo a; sleep 0.2; echo b; sleep 0.2; printf c; } | "$SELF" -c 'while read x || [ -n "$x" ]; do s=$s$x; done; echo $s'

printf 'k 1\nj 2\nk 3\n' | "$SELF" -c 'while read k v; do l+=("$k$v"); [ "$k" = k ] && n=$((n+1)) || continue; [[ $v == [23] ]] && last=$v; done; echo "${l[@]}" $n $last'; printf '%s\n' a.c b.h '' 'x y' | "$SELF" -c 'while read -r f; do if [[ $f == *.c ]]; then c=${f%.c}; elif [ -z "$f" ]; then e=1; else o="$o$f,"; fi; done; echo "$c $e $o"'

printf '%s\n' 'while read -r a || [ -n "$a" ]; do s="$s$a"; done; echo "$s"' > w; seq 20000 | sh -c 'exec 3<&0; for i in 1 2 3 4; do "$SELF" w <&3 >o$i & done; wait'; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do s="$s$a"; done; echo "$s"' > w; seq 40000 | sh -c 'exec 3<&0; "$SELF" w <&3 >o1 & cat <&3 >o2 & "$SELF" w <&3 >o3 & wait'; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*

printf '%s\n' 'while read -r a || [ -n "$a" ]; do s="$s$a"; done; echo "$s"' > w; mkfifo p; seq 20000 > p & sh -c 'exec 3<p; "$SELF" w <&3 >o1 & "$SELF" -c "while read -r a || [ -n \"\$a\" ]; do echo \"\$a\"; done" <&3 >o2 & wait'; wait; cat o* | tr -d '\n' | fold -w 1 | sort | uniq -c; rm o*; rm p
'''
# What an error ends: the line, the text of an eval, the script or nothing. And what stays of x=1 in front of a function.
ERRORS = r'''
f() { export x; }; x=o; x=t f; echo $x; env | grep ^x=

outer() { kind=inner setter; }; setter() { export kind; }; kind=script; kind=outer outer; echo "now $kind"; sh -c 'echo "child sees ${kind-none}"'

f() { local x; echo "[${x-U}]"; g; }; g() { local x; echo "[${x-U}]"; }; x=v f; x=w; f

f() { local y+=b; echo "$y"; }; y=a f; y=z; f; echo $y

x=1; f() { (unset x; echo ${x-u}); unset x; echo ${x-u}; }; x=t f; echo ${x-u}

x=1; (f() { export x; }; x=2 f; echo $x); echo $x; env | grep -c ^x=

f() { readonly x; }; x=3 f; echo $x; (x=4; echo no); echo $?

f() { x=9; }; x=1; x=2 f; echo $x; x=2 eval "x=7"; echo $x; x=2 eval "export x"; echo $x

echo a > f; [ -s /dev/stdin ] < f; echo $?; test -f /dev/stdin < f; echo $?; [[ -p /dev/stdin ]] < f; echo $?; echo x | { [ -p /dev/stdin ]; echo $?; }; [ /dev/stdin -ef f ] < f; echo $?; [ f -ef nof ]; echo $?; [[ f -ef ./f ]]; echo $?

x=$(echo hi >/dev/stdout); echo "[$x]"; x=$(echo hi >/dev/fd/1; echo no >/dev/stderr); echo "[$x]"; { echo e >/dev/stderr; } 2>f; cat f; { echo o >/dev/stdout; } >f; cat f; x=$(echo b >>/dev/stdout; ls /none 2>/dev/stdout | wc -l); echo "$x"

x=$([ -p /dev/stdout ] && echo pipe); echo $x; cat < /dev/stdin <<< hi; read v < /dev/stdin <<< no; echo p | { read v < /dev/stdin; echo $v; }

sleep 0.1 & p=$!; sleep 0.3; kill -0 $p 2>/dev/null; echo $?; wait $p; echo $?; (exit 5) & p=$!; sleep .2; kill $p 2>/dev/null; echo $?; wait $p; echo $?

trap "echo u" USR1; (sleep .2; kill -USR1 $$; sleep .2; exit 3) & wait; echo $?; wait $!; echo $?; wait $!; echo $?

trap : CHLD; sleep .1 & sleep .2 & wait; echo $?; (exit 3) & wait -n; echo $?

abc=def > /no/x; echo "$? $abc"; a=1 b=$(echo 2; exit 4) >/dev/null; echo "$? $a $b"; a=($(exit 4)) > $(echo f; exit 9); echo $?; > g; echo $?; > /no/g; echo $?

((( 1 )) && echo in); echo $((2)); echo $(( (1+2)*3 )); echo $((echo a); (echo b)); ( (echo c); echo d ); x=$(( 1 ? (2) : 3 )); echo $x

for i in 1 2; do break 0; echo in; done; echo $?; for i in 1 2; do for j in 1 2; do continue 0; done; echo in; done; echo $?; for i in 1 2; do break 9; done; echo $?; (for i in 1; do break x; done; echo no); echo $?

x=abc; y=ab]; p="[^]]"; echo ${y//$p/z} ${x//[^]]/z} ${y//[^]a]/z} ${y//[!]]*/z} ${x//[^b]/z} ${x/[!]c]/z}; case a in $p) echo y;; esac

declare -A a; a=([j]=1 2 3); echo $? ${#a[@]} ${a[j]}; a=(x 1 y 2); echo ${a[x]}${a[y]}; a=(k v l); echo ${#a[@]} "[${a[l]}]"; a+=(m 5); echo ${#a[@]}

set -e; while :; do echo turn; break 0; echo behind; done; echo unreachable

half() { echo start; echo $((8 / zero)); echo rest of half; }; half; echo rest of line
echo "next line has $?"; if echo cond; then echo before; : $((5 % 0)); echo after; fi; echo tail
echo "and here $?"
echo d; for i in 1 2; do echo $i; x=$((1/0)); done
echo e $?
false || echo $((1/0)) || echo f
echo g \
 $((1/0)); echo h
trap "echo bye" EXIT; echo $((1/0)); echo i

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo $((1/0)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo $((1/0)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo $((1/0)); echo in; }; f; echo same $?
echo next $?
eval 'echo $((1/0)); echo in'; echo same $?
echo next $?
(echo $((1/0)); echo in); echo same $?; v=$(echo $((1/0)); echo in); echo "$v" $?; { echo $((1/0)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; r=2; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; r=2 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { r=2; echo in; }; f; echo same $?
echo next $?
eval 'r=2; echo in'; echo same $?
echo next $?
(r=2; echo in); echo same $?; v=$(r=2; echo in); echo "$v" $?; { r=2; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; r=2 true; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; r=2 true || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { r=2 true; echo in; }; f; echo same $?
echo next $?
eval 'r=2 true; echo in'; echo same $?
echo next $?
(r=2 true; echo in); echo same $?; v=$(r=2 true; echo in); echo "$v" $?; { r=2 true; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; r=2 /bin/true; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; r=2 /bin/true || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { r=2 /bin/true; echo in; }; f; echo same $?
echo next $?
eval 'r=2 /bin/true; echo in'; echo same $?
echo next $?
(r=2 /bin/true; echo in); echo same $?; v=$(r=2 /bin/true; echo in); echo "$v" $?; { r=2 /bin/true; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; export r=2; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; export r=2 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { export r=2; echo in; }; f; echo same $?
echo next $?
eval 'export r=2; echo in'; echo same $?
echo next $?
(export r=2; echo in); echo same $?; v=$(export r=2; echo in); echo "$v" $?; { export r=2; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; x=$((1+)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; x=$((1+)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { x=$((1+)); echo in; }; f; echo same $?
echo next $?
eval 'x=$((1+)); echo in'; echo same $?
echo next $?
(x=$((1+)); echo in); echo same $?; v=$(x=$((1+)); echo in); echo "$v" $?; { x=$((1+)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; : $((08)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; : $((08)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { : $((08)); echo in; }; f; echo same $?
echo next $?
eval ': $((08)); echo in'; echo same $?
echo next $?
(: $((08)); echo in); echo same $?; v=$(: $((08)); echo in); echo "$v" $?; { : $((08)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; ((1/0)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; ((1/0)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { ((1/0)); echo in; }; f; echo same $?
echo next $?
eval '((1/0)); echo in'; echo same $?
echo next $?
(((1/0)); echo in); echo same $?; v=$(((1/0)); echo in); echo "$v" $?; { ((1/0)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; ((r=2)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; ((r=2)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { ((r=2)); echo in; }; f; echo same $?
echo next $?
eval '((r=2)); echo in'; echo same $?
echo next $?
(((r=2)); echo in); echo same $?; v=$(((r=2)); echo in); echo "$v" $?; { ((r=2)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${x:1:-9}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${x:1:-9} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${x:1:-9}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${x:1:-9}; echo in'; echo same $?
echo next $?
(echo ${x:1:-9}; echo in); echo same $?; v=$(echo ${x:1:-9}; echo in); echo "$v" $?; { echo ${x:1:-9}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${u?gone}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${u?gone} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${u?gone}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${u?gone}; echo in'; echo same $?
echo next $?
(echo ${u?gone}; echo in); echo same $?; v=$(echo ${u?gone}; echo in); echo "$v" $?; { echo ${u?gone}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${a[@]:1:-1}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${a[@]:1:-1} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${a[@]:1:-1}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${a[@]:1:-1}; echo in'; echo same $?
echo next $?
(echo ${a[@]:1:-1}; echo in); echo same $?; v=$(echo ${a[@]:1:-1}; echo in); echo "$v" $?; { echo ${a[@]:1:-1}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${!z}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${!z} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${!z}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${!z}; echo in'; echo same $?
echo next $?
(echo ${!z}; echo in); echo same $?; v=$(echo ${!z}; echo in); echo "$v" $?; { echo ${!z}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; a[-9]=1; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; a[-9]=1 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { a[-9]=1; echo in; }; f; echo same $?
echo next $?
eval 'a[-9]=1; echo in'; echo same $?
echo next $?
(a[-9]=1; echo in); echo same $?; v=$(a[-9]=1; echo in); echo "$v" $?; { a[-9]=1; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${a[-9]}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${a[-9]} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${a[-9]}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${a[-9]}; echo in'; echo same $?
echo next $?
(echo ${a[-9]}; echo in); echo same $?; v=$(echo ${a[-9]}; echo in); echo "$v" $?; { echo ${a[-9]}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${a[1 2]}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${a[1 2]} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${a[1 2]}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${a[1 2]}; echo in'; echo same $?
echo next $?
(echo ${a[1 2]}; echo in); echo same $?; v=$(echo ${a[1 2]}; echo in); echo "$v" $?; { echo ${a[1 2]}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; a[1 2]=3; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; a[1 2]=3 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { a[1 2]=3; echo in; }; f; echo same $?
echo next $?
eval 'a[1 2]=3; echo in'; echo same $?
echo next $?
(a[1 2]=3; echo in); echo same $?; v=$(a[1 2]=3; echo in); echo "$v" $?; { a[1 2]=3; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; unset r; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; unset r || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { unset r; echo in; }; f; echo same $?
echo next $?
eval 'unset r; echo in'; echo same $?
echo next $?
(unset r; echo in); echo same $?; v=$(unset r; echo in); echo "$v" $?; { unset r; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; read r <<< x; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; read r <<< x || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { read r <<< x; echo in; }; f; echo same $?
echo next $?
eval 'read r <<< x; echo in'; echo same $?
echo next $?
(read r <<< x; echo in); echo same $?; v=$(read r <<< x; echo in); echo "$v" $?; { read r <<< x; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; for r in 1; do :; done; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; for r in 1; do :; done || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { for r in 1; do :; done; echo in; }; f; echo same $?
echo next $?
eval 'for r in 1; do :; done; echo in'; echo same $?
echo next $?
(for r in 1; do :; done; echo in); echo same $?; v=$(for r in 1; do :; done; echo in); echo "$v" $?; { for r in 1; do :; done; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; [[ 1/0 -eq 1 ]]; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; [[ 1/0 -eq 1 ]] || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { [[ 1/0 -eq 1 ]]; echo in; }; f; echo same $?
echo next $?
eval '[[ 1/0 -eq 1 ]]; echo in'; echo same $?
echo next $?
([[ 1/0 -eq 1 ]]; echo in); echo same $?; v=$([[ 1/0 -eq 1 ]]; echo in); echo "$v" $?; { [[ 1/0 -eq 1 ]]; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; m[]=1; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; m[]=1 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { m[]=1; echo in; }; f; echo same $?
echo next $?
eval 'm[]=1; echo in'; echo same $?
echo next $?
(m[]=1; echo in); echo same $?; v=$(m[]=1; echo in); echo "$v" $?; { m[]=1; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo ${m[$n]}; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo ${m[$n]} || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo ${m[$n]}; echo in; }; f; echo same $?
echo next $?
eval 'echo ${m[$n]}; echo in'; echo same $?
echo next $?
(echo ${m[$n]}; echo in); echo same $?; v=$(echo ${m[$n]}; echo in); echo "$v" $?; { echo ${m[$n]}; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; printf -v r x; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; printf -v r x || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { printf -v r x; echo in; }; f; echo same $?
echo next $?
eval 'printf -v r x; echo in'; echo same $?
echo next $?
(printf -v r x; echo in); echo same $?; v=$(printf -v r x; echo in); echo "$v" $?; { printf -v r x; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; unset "a[-9]"; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; unset "a[-9]" || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { unset "a[-9]"; echo in; }; f; echo same $?
echo next $?
eval 'unset "a[-9]"; echo in'; echo same $?
echo next $?
(unset "a[-9]"; echo in); echo same $?; v=$(unset "a[-9]"; echo in); echo "$v" $?; { unset "a[-9]"; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; shift 1 2; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; shift 1 2 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { shift 1 2; echo in; }; f; echo same $?
echo next $?
eval 'shift 1 2; echo in'; echo same $?
echo next $?
(shift 1 2; echo in); echo same $?; v=$(shift 1 2; echo in); echo "$v" $?; { shift 1 2; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; return 1 2; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; return 1 2 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { return 1 2; echo in; }; f; echo same $?
echo next $?
eval 'return 1 2; echo in'; echo same $?
echo next $?
(return 1 2; echo in); echo same $?; v=$(return 1 2; echo in); echo "$v" $?; { return 1 2; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; break 1 2; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; break 1 2 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { break 1 2; echo in; }; f; echo same $?
echo next $?
eval 'break 1 2; echo in'; echo same $?
echo next $?
(break 1 2; echo in); echo same $?; v=$(break 1 2; echo in); echo "$v" $?; { break 1 2; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; for ((i=1/0;;)); do break; done; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; for ((i=1/0;;)); do break; done || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { for ((i=1/0;;)); do break; done; echo in; }; f; echo same $?
echo next $?
eval 'for ((i=1/0;;)); do break; done; echo in'; echo same $?
echo next $?
(for ((i=1/0;;)); do break; done; echo in); echo same $?; v=$(for ((i=1/0;;)); do break; done; echo in); echo "$v" $?; { for ((i=1/0;;)); do break; done; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; echo x > $((1/0)); echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; echo x > $((1/0)) || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { echo x > $((1/0)); echo in; }; f; echo same $?
echo next $?
eval 'echo x > $((1/0)); echo in'; echo same $?
echo next $?
(echo x > $((1/0)); echo in); echo same $?; v=$(echo x > $((1/0)); echo in); echo "$v" $?; { echo x > $((1/0)); echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; getopts a r; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; getopts a r || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { getopts a r; echo in; }; f; echo same $?
echo next $?
eval 'getopts a r; echo in'; echo same $?
echo next $?
(getopts a r; echo in); echo same $?; v=$(getopts a r; echo in); echo "$v" $?; { getopts a r; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; local w=1; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; local w=1 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { local w=1; echo in; }; f; echo same $?
echo next $?
eval 'local w=1; echo in'; echo same $?
echo next $?
(local w=1; echo in); echo same $?; v=$(local w=1; echo in); echo "$v" $?; { local w=1; echo in; } | cat
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; x=(1 2) r=3; echo same $?
echo next $?

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; set -e; x=(1 2) r=3 || echo or; echo same
echo next

readonly r=1; set -- a b; x=abc; a=(1 2 3); declare -A m; f() { x=(1 2) r=3; echo in; }; f; echo same $?
echo next $?
eval 'x=(1 2) r=3; echo in'; echo same $?
echo next $?
(x=(1 2) r=3; echo in); echo same $?; v=$(x=(1 2) r=3; echo in); echo "$v" $?; { x=(1 2) r=3; echo in; } | cat
echo next $?
'''
# What only bash 5 has, and what gsh once refused.
NEW = r'''
set -u; echo ${#a[@]}; echo on

set -u; echo ${#a[*]}; echo on

set -u; a=(); echo ${#a[@]} "${a[@]}"; declare -a b; echo "${#b[@]}"; echo on

set -u; declare -A b; echo "${#b[@]}"; echo on

set -u; a=x; echo ${#a[@]}; a=(1); unset 'a[0]'; echo ${#a[@]}; echo on

set -u; echo ${#a[3]}; echo on

set -u; a=(1); echo ${#a[3]}; echo on

set -u; echo ${#a}; echo on

set -u; echo "${a[@]}" "${a[*]}" ${!a[@]}; echo on

set -u; f() { local n=${#args[@]}; echo $n; }; f; echo on

set -u; f() { local -a l; echo ${#l[@]}; l+=(1); echo ${#l[@]}; }; f; for x in "${none[@]}"; do echo $x; done; (( ${#none[@]} > 0 )) && echo y; echo on

set -u; [ ${#none[@]} -gt 0 ] || echo n; echo on

set -u; echo ${a[@]:1}; echo ${a[@]/x/y}; echo ${a[@]-d} ${#@} $#; echo on

set -u; declare -n r=q; echo ${#r[@]}; echo on

(set -u; echo ${#a[@]}; echo no); echo $?; set -u; x=$(echo ${#a[@]}; echo no) || echo "f $?"; if [ "${#b[@]}" -eq 0 ]; then echo zero; fi; echo on

set -u; a=(1); unset 'a[0]'; echo ${#a[@]}; echo on

set -u; a=x; echo ${#a[0]}; echo ${#a[3]}; echo on

set -u; declare -A m=([k]=v); echo ${#m[z]}; echo ${#m[@]}; unset 'm[k]'; echo ${#m[@]}; echo on

set -u; declare -a a; echo ${#a[0]}; echo on

set -u; a+=(); echo ${#a[@]}; read -a b <<< ""; echo ${#b[@]}; mapfile -t c < /dev/null; echo ${#c[@]}; echo on

set -u; declare -a a=(); declare -n r=a; echo ${#r[@]}; a=(1 2); echo ${#r[@]}; echo on

set -u; unset a; a[2]=x; unset 'a[2]'; echo ${#a[@]}; unset a; echo ${#a[@]}; echo on

set -u; IFS=; echo ${#DIRSTACK[@]} ${#GROUPS[@]}; x=y; echo ${#x[*]}; echo on

set -u; ( : ${#a[@]} ); echo $?; echo "$(( ${#a[@]} + 1 ))"; echo on

set -u; : "${a[0]}"; echo on

set -u; : "${#a[0]}"; echo on

set -u; declare -a a; a=(); echo ${#a[@]}; declare -p a; declare -A t; t=(); echo ${#t[@]}; declare -a c; c[1]=x; unset 'c[1]'; echo ${#c[@]}; declare -a d; d+=(); echo ${#d[@]}; declare -a e; read -a e <<< ''; echo ${#e[@]}; mapfile -t e < /dev/null; echo ${#e[@]}; declare -a g; echo ${g[@]}; echo on; echo ${#g[@]}

declare -a a; declare -p a; a=(); declare -p a; f() { local -a l; declare -p l; l=(); declare -p l; }; f; declare -A t; t[x]=; unset 't[x]'; declare -p t; declare -a a; declare -p a

touch ab abc 'a[b]' 'a*c' ']x' x1; b='['; e=']'; s='*'; q='?'; echo a$b"b"$e; echo a${b}b$e*; echo $b"ab"$e*; echo "a"$s; echo "a$s"; echo a"*"$s; echo a$q; echo $b$b; echo a$b$e; v='a\*'; echo $v; echo $v"c"; w='a\'; echo $w*; echo $w"*c"; echo $w$s; echo "$w"$s

n=5; m=; u='x y'; t=' z '; set -- $n$m a$n "$n$m" $m$m "$m$m" $m"" a$u b"$u"c $t$n $n$t. "$t$n"; echo $#; printf '<%s>' "$@"; echo; IFS=5; set -- a$n b$n$n. "c$n" $u$n; echo $#; printf '<%s>' "$@"; echo; IFS=; set -- a$u $m$m $n$u; echo $#; printf '<%s>' "$@"; unset IFS; echo; set -- $nope$m a$nope "$nope$m"; echo $#

set -u; n=1; echo "a$n" a$n; (echo "a$nope"); echo $?; (x=a$nope; echo no); echo $?; l=(1 2); echo a$l "b$l" "c$n$l"; declare -A k; k[a$n]=v; echo ${k[a1]}; declare -n r=n; echo "r$r" r$r; echo "s$SECONDS" | grep -c '^s[0-9]'

shopt -s extglob nullglob; touch ax bx; p='+(a|b)'; a=@; echo $p"x"; echo "$p"x; echo $p$p; echo $a"(a|b)"x; echo a$a; echo !(a*); z='!(a*)'; echo $z; echo x$z; echo "x"$z; case ax in $p"x") echo in;; esac; case 'a*' in a"*") echo star;; esac; x='a*b'; echo ${x/"*"/-} ${x/\*/&&} "${x#a"*"}" ${x%"*b"}; y='&'; echo ${x/a/$y$y} ${x/a/"$y"} ${x/a/x$y}

x=$((1+(2*3))); eval 'y=$(((1+2)*3)); z=$((2)); ((w=(1+1)*2)); echo $x $y $z $w'; echo $(( (1) )) $((")"0 2>/dev/null)); (( (1) )) && ((echo in); echo out); echo $((echo a); echo b)

(eval 'echo $((1/0)); echo no'; echo z); echo $?; x=abc; (eval 'echo ${x:1:-9}'; echo z); echo $?; y=$(eval 'echo $((1/0))'; echo z); echo "[$y]" $?

f() { eval 'echo $((1/0))'; echo z; }; f; echo $?; (f; echo w); echo $?; y=$(f; echo w); echo "[$y]" $?

echo 'echo $((1/0)); echo no' > s; (. ./s; echo z); echo $?; . ./s; echo z $?; x=$(. ./s; echo z); echo "$x" $?

(eval 'a[]=1'; echo z); echo $?; (eval 'a=(1 2); a[-5]=1'; echo z); echo $?; (eval 'readonly r=1; r=2'; echo z); echo $?; (eval 'echo ${!nope}'; echo z); echo $?; (eval 'readonly q; unset q'; echo z)

{ eval 'echo $((1/0))'; echo z; } | cat; : | { eval 'echo $((1/0))'; echo z; }; echo ${PIPESTATUS[@]}; { eval 'echo $((1/0))'; echo z; } & wait $!; echo $?; cat <(eval 'echo $((1/0))'; echo z)

(eval 'echo $((1/0))' || echo or; echo z); echo $?; if (eval 'echo $((1/0))'; echo in); then echo y; else echo n; fi; (trap 'echo ex $?' EXIT; eval 'echo $((1/0))'; echo z); (eval "eval 'echo \$((1/0))'; echo mid"; echo z); echo $?

umask 7777; umask; umask 1022; umask; umask 0022; umask 10000; echo $?; umask

trap 'echo die$?' EXIT; kill -TERM $$; echo no

f() { local -; local -p; local a=1; local -p; }; f

(exit 7) | (exit 3) | true & p=$!; wait $p; echo $?; set -o pipefail; (exit 7) | (exit 3) | true & p=$!; wait $p; echo $?; wait $p; echo $?

x=$(trap 'echo in' EXIT; f() { eval 'echo ${x?gone}'; echo z; }; f; echo w); echo "[$x]" $?; trap 'eval "echo \$((1/0))"; echo t' USR1; kill -USR1 $$; echo on; (trap 'eval "echo \$((1/0))"; echo t' USR1; kill -USR1 $BASHPID; echo on); echo $?

shopt -s lastpipe; : | { eval 'echo $((1/0))'; echo z; }; echo $?; (set -e; eval 'echo $((1/0))' || echo or; echo z); echo $?; for i in 1 2; do (eval 'echo $((1/0))'; echo z) && echo y; done; (while :; do eval 'echo $((1/0))'; echo z; break; done; echo w); echo $?

(cat <(eval 'x=$((08))'; echo z); echo w); (source /dev/stdin <<< 'echo $((2/0))'; echo z); echo $?; $(eval 'echo $((1/0))'; echo echo hi); echo $?

trap 'echo die$?' EXIT; false; kill -TERM $$; echo no

trap 'echo die$?' EXIT; f() { return 5; }; f; kill -HUP $$; echo no

trap 'echo die$?' EXIT; x=$(exit 4); kill -TERM $$

trap 'echo die$?' EXIT; (exit 9); kill -s USR1 $$ || echo a; echo no

trap 'echo die$?; exit 6' EXIT; (exit 9); kill -TERM $$; echo no

(trap 'echo die$?' EXIT; (exit 9); kill -TERM $BASHPID; echo no); echo $?

shopt -s localvar_inherit; f() { local x; g; }; g() { local x; h; }; h() { local x; echo "[${x-U}]"; }; x=v f; export y=1; k() { local y; declare -p y; sh -c 'echo "[$y]"'; }; k; shopt -u localvar_inherit; x=v f; k

(BASH_ARGV0=x; echo $0); [ "$0" = x ] || echo kept; BASH_ARGV0=k; echo $0; x=$(BASH_ARGV0=n; echo $0); echo $x $0; f() { (BASH_ARGV0=q; echo $0); echo $0; }; f

declare -A m; k=; f() { read "m[$k]" <<< x; echo $?; }; f; read 'm[a]' <<< y; echo ${m[a]}; printf '1\n2\n3\n' > n; { read a; read 1x; echo $?; read b-c; echo $?; read 'm[z]' b; echo $a ${m[z]} $b; } < n; read a 2b <<< 'x y'; echo $? $a

declare -p OLDPWD; export | cut -d= -f1 | grep OLD; cd /; declare -p OLDPWD | cut -d= -f1; env | grep -c OLDPWD

for v in "${!BASH_VERS@}"; do echo $v; done; echo ${!SECO*} ${!RAND@} ${!UI*} ${!EUI*} ${!PPI*}; declare -p BASH_VERSINFO UID EUID PPID | tr -d '0-9."[]=' | cut -c1-30; set | grep -c '^RANDOM=\|^SECONDS=\|^LINENO='; echo $RANDOM $SECONDS > f; set | grep -c '^RANDOM=\|^SECONDS=\|^LINENO='; rm f

compgen -W "alpha beta alto" al; echo $?; compgen -W "a b"; compgen -W "a b" x; echo $?; f() { :; }; g1() { :; }; compgen -A function; compgen -A function g; compgen -k | tr '\n' ' '; compgen -b | tr '\n' ' '; x1=1; compgen -v x1; mkdir dd; touch da; compgen -d; compgen -f d | sort; compgen -e PAT; compgen -a; echo $?; compgen -A bad; echo $?; compgen -Z; echo $?; compgen; echo $?; compgen -W 'x y' -P '<' -S '>'; compgen -W '$((1+2)) "a b"'; compgen -W 'a b c' -X b; compgen -W 'a b c' -X '!b'; compgen -f -- /etc/passw | grep -x /etc/passwd; compgen -c ech | grep -c echo; IFS=:; compgen -W 'a b:c' -- a

env -i "$SELF" -c 'echo $TERM $SHELL $OPTERR; export | cut -d= -f1; set | grep "^SHELL=\|^TERM="'

set -- a b c; (shift; echo $@; set -- x y; echo $@; (shift; echo $@); echo $@); echo $@; y=$(set -- 1 2; shift; echo $@); echo $y $@

set -- a b; f() { (set -- z; echo $@; shift; echo $#); echo $@; set -- q r s; (shift 2; echo $@); echo $@; }; (f 1 2; echo $@; shift; echo $@); echo $@; x=$(f 7); echo "$x" $@

mkdir -p d/e; q() { echo ${PWD##*/} ${OLDPWD##*/}; }; (cd d; q; (cd e; q; cd ..; q); q; x=$(cd e; q; cd /; pwd); echo "$x"; q); cd d; (cd ..; ls -d d; cd d/e; q); q; f() { cd e; (cd ..; q; ls); q; }; (f; q; ls); q; ls

echo 'echo $@; set -- n m; echo $@; shift; echo $@' > s; set -- a b c; (. ./s k l; echo $@); echo $@; (. ./s; echo $@); echo $@; f() { . ./s o; echo $@; }; (f 5 6; echo $@); echo $@; (. ./s p; set -- t; echo $@); echo $@

set -- a b; (trap 'echo $@' EXIT; set -- c; f() { set -- d; exit 3; }; f); echo $? $@; x=$(trap 'echo $@' EXIT; shift; f() { shift; exit 2; }; f 1 2); echo $? $x $@

set -- a b; (set -o errexit; f() { shift; false; echo no; }; f 1 2 3); echo $? $@; for i in 1 2; do (shift $i; echo $# $@); done; echo x | { shift; echo $@; }; echo $@

f() { local a=1 b=$a c; echo "$a|$b|${c-unset}"; local a=2 a=3 b="$a$a"; echo "$a|$b"; }; a=9 b=(1 2); f; echo $a ${b[@]}; g() { local b=5; b+=6; echo $b ${#b[@]}; local d=(1 2) e=$b; echo ${d[1]} $e; }; g; echo ${b[@]}

f() { local x=1; ((x++)); local y=$((x*2)) z="$x $y"; echo $x $y $z; unset x; local x; echo "${x-none}"; }; x=7; f; echo $x; readonly r=1; h() { local r=2; echo "no $r"; }; h; echo $?; k() { local IFS=:; local v="$*" w=$*; echo "$v" "$w"; }; k 1 2 3

a+=(1 2); a+=(3 "4 5"); echo ${#a[@]} "${a[3]}"; b=x; b+=(y); echo ${b[@]} ${#b[@]}; c=("${a[@]}" z); echo ${#c[@]} ${c[4]}; c=("${c[@]:1}"); echo ${#c[@]} "${!c[@]}"; d[5]=q; d+=(r s); echo ${!d[@]}; e=(); e+=(); echo ${#e[@]}; declare -i n=(1+1 2+2); n+=(3+3); echo ${n[@]}; declare -u t=(ab cd); t+=(ef); echo ${t[@]}

[[ a5 == a*5 ]]; echo $?; [[ xaay == x+(a)y ]]; echo $?; p='x@(a|b)y'; [[ xby == $p ]]; echo $?; [[ 'x(' == x\( ]]; echo $?; [[ xby == "$p" ]]; echo $?; [[ abc != a@(x|b)c ]]; echo $?; case 'a|b' in "a|b") echo y;; esac; q='(-)'; case 'a(-)' in a"$q") echo y2;; esac; echo "${q/"("/x}" "${q//[-(]/y}"

[ $(echo 5) -lt 6 ] && echo l; [ -f /etc/passwd ] && echo f; true() { echo mine; return 4; }; true; echo $?; unset -f true; true; echo $?; :() { echo colon $#; }; : a; :; unset -f :; x=3; until [ $x -le 0 ]; do x=$((x-1)); done; echo $x; test() { echo t; }; test 1 -lt 2; unset -f test; echo $LINENO

env 'BASH_FUNC_f%%=() {  echo hi $1
}' "$SELF" -c 'f 3; g() { f $1; }; echo $LINENO
g 4; type -t f; "$SELF" -c "f 5"'; echo $?

select x in a; do echo; done

coproc ls

alias a=b

shopt -s nullglob

mapfile -t a

let x=1

declare -i x

declare -n x=y

set -x

set -o posix

read -t 1 x

echo ${x@Q}

kill %1

trap 'echo' ERR

trap 'echo' DEBUG

jobs

echo ${x@U}

echo ${!x*}

[[ a == @(a|b) ]]

[[ a =~ \w ]]

exec 3< f

echo a >&-

echo 3> f

echo 10> f

echo a <> f

echo a |& cat

echo $"a"

{ trap 'if' EXIT; }

printf '%(%Y)T' 1

exec

cat <(alias a=b)

echo a >&>(cat)

exec < f

10> f

echo "$-"
shopt -s nullglob; touch a1 a2 b; echo a* z*; shopt -u nullglob; echo z*; shopt -q nullglob; echo $?; shopt -s dotglob nocaseglob; touch .h A3; echo *; shopt -s globstar; mkdir -p d/e; touch d/e/f; echo **/f

shopt -s failglob; echo z*; echo $?; shopt -u failglob; echo z*; shopt -s nocasematch; [[ ABC == abc ]]; echo $?; case X in x) echo same;; esac; shopt -s lastpipe; echo a | read x; echo "$x"

shopt -s extglob
x=foobar.tar.gz; echo ${x%.@(gz|bz2)} ${x/+(o)/0} ${x##*(f|o)}; touch f1 f2 g1; echo !(f*) ?(f)1 @(f1|g1); [[ aab == +(a)b ]]; echo $?; case abab in *(ab)) echo yes;; esac

type cd if ls_ f; f() { echo hi; }; type -t cd if f cat ls_; type -a -t cd; type f; command -v cd f if; command -V cd

mapfile -t a < <(seq 5); echo "${a[@]}" ${#a[@]}; mapfile -t -n 2 -s 1 a < <(seq 5); echo "${a[@]}"; mapfile -O 3 a < <(seq 2); declare -p a; mapfile -d : -t b <<< a:b:c; echo "${b[@]}"; f() { echo "$1 $2"; }; mapfile -t -c 2 -C f a < <(seq 5)

let x=1+2 y=x*2; echo $x $y; let 'z = x > y'; echo $? $z; let x++; echo $? $x; let 0; echo $?

f() { local -n r=$1; r=new; r+=er; }; x=old; f x; echo $x; declare -n q=arr; q=(1 2 3); echo ${arr[1]} ${#q[@]} ${!q}; unset -n q; echo ${arr[*]}

declare -i n=3+4; n+=2; echo $n; declare -l lo=ABC; declare -u up=abc; echo $lo $up; declare -p n lo up; declare -A m=([a]=1 [b c]=2); echo ${m[b c]} ${#m[@]}; declare -r k=1; (k=2); echo $?; declare -x e=5; env | grep ^e=

x='a b'; y=$'n\n1'; printf '%s\n' "${x@Q}" "${y@Q}" "${x@U}" "${x@u}" "${x@A}"; z=(1 'b c'); echo "${z[@]@Q}" "${z[@]@A}"; declare -i i=1; echo "${i@a}" "${z@a}"

abc1=1; abc2=2; echo ${!abc*}; echo "${!abc@}"; x=abc1; echo ${!x}; a=(q r s); echo ${!a[@]}; y='a[1]'; echo ${!y}

trap 'echo "err $? $LINENO"' ERR; false; true; ! true; false || true; (exit 4); f() { false; }; f; trap - ERR; false; echo end

set -E; trap 'echo "err in ${FUNCNAME[0]-top}"' ERR; f() { false; true; }; f; x=$(false; echo y); echo $x

set -eE; trap 'echo "died: $BASH_COMMAND"' ERR; trap 'echo exit $?' EXIT; f() { ls /none 2>/dev/null; echo no; }; f; echo no

trap 'echo "+ $BASH_COMMAND"' DEBUG; x=1; echo $x; for i in 1 2; do :; done; trap - DEBUG; echo end

set -T; trap 'echo ret' RETURN; f() { echo in; }; f; trap - RETURN; f

f() { g; }; g() { echo "${FUNCNAME[*]} | ${BASH_LINENO[*]} | ${#BASH_SOURCE[@]}"; caller; caller 0; }
f

exec 3> f; echo a >&3; echo b >&3; exec 3>&-; cat f; exec 4< f; read x <&4; read y <&4; echo $x $y; exec 4<&-; exec {fd}> g; echo c >&$fd; exec {fd}>&-; cat g; [ $fd -ge 10 ]; echo $?

exec 3>&1; x=$(echo in; echo out >&3); echo "[$x]"; { echo e >&2; } 2>&1 | cat; echo q 3>&1 >&3 | cat; exec > f; echo hidden; exec >&3; cat f

{ echo a; echo b >&2; } |& sort; exec 5<> f; echo xy >&5; cat f; echo gone >&9; echo $?; cat 0<<E 3<<F <&3
one
E
three
F

printf 'a:b c\0d e\0' | while IFS= read -r -d '' x; do echo "[$x]"; done; read -n 3 x <<< abcdef; echo $x; read -N 4 x <<< 'a b c'; echo "$x"; read -r -p prompt x <<< 'a\b'; echo "$x"; read -a l -d : <<< 'a b:c'; echo ${l[1]}; read -t 0.01 x < /dev/null; echo $?

pushd / >/dev/null; pwd; pushd /tmp > /dev/null; dirs | wc -w; popd > /dev/null; pwd; popd >/dev/null; mkdir r; ln -s r l; cd l; cd -P .; basename "$PWD"; cd ..; cd -L l; basename "$PWD"; basename "$(pwd -P)"

umask; umask 077; touch f; stat -c %a f; umask -S; umask u=rwx,go=rx; umask; (umask 0); umask; ulimit -n 100; ulimit -n; ulimit -Hc 0; ulimit -c

coproc { while read x; do echo "got $x"; done; }; echo a >&${COPROC[1]}; read y <&${COPROC[0]}; echo $y; eval "exec ${COPROC[1]}>&-"; wait $COPROC_PID; echo $?; coproc N (cat); echo q >&${N[1]}; read z <&${N[0]}; echo $z

PS3='pick: '; select x in one two; do echo "$REPLY $x"; [ "$x" = two ] && break; done <<< $'1\n9\n2'; echo $?

(time true) 2>&1 | grep -c real; TIMEFORMAT=%%; time :; { time -p :; } 2>&1 | cut -d' ' -f1; echo $?

(set -x; x=1; echo "a b" $x; [[ $x == 1 ]]; for i in 1; do :; done; f() { :; }; f 'q r'; ((x++))) 2>&1; PS4='> '; { set -x; } 2>/dev/null; { echo a; } 2>&1; { set +x; } 2>/dev/null

echo $-; set -o noclobber; echo a > f; echo b > f; echo $?; echo c >| f; cat f; set +C; set -f; echo *; set +f; set -a; q=1; set +a; env | grep ^q=; [[ -o errexit ]]; echo $?; set -o | wc -l

printf '%(%Y-%m-%d)T\n' 0; printf '%q\n' 'a b' $'n\n' "it's" ''; printf -v x '%05d' 42; echo $x; printf -v a[2] z; echo ${a[2]}; printf '%s' a%b; printf '%b|%c\n' 'a\tb' xyz

[ ${#RANDOM} -gt 0 ]; echo $?; [ $BASHPID = $$ ]; echo $?; (echo $BASH_SUBSHELL; [ $BASHPID = $$ ]; echo $?); echo $BASH_SUBSHELL $OSTYPE ${BASH_VERSINFO[0]}; [ $EPOCHSECONDS -gt 1000000000 ]; echo $?; [ $PPID -gt 0 ]; echo $?; SECONDS=5; echo $SECONDS

declare -f f; f() { local x=1; if [ $x = 1 ]; then echo "a  b"; fi; for i in 1 2; do echo $i; done; case $x in a|b) echo;; *) :; esac; while read l; do echo "$l"; done < x | cat; }; declare -f f; declare -F; export -f f; bash -c 'declare -F f'

hash -r; hash cat; hash -t cat; builtin echo a; alias x=y; alias; unalias x; alias; exec 2>&1; (exec -a named sh -c 'echo $0'); (exec true; echo no); echo $?

sleep 0.1 & p=$!; jobs -p | grep -c .; wait -n; echo $?; (exit 7) & wait $!; echo $?; (exit 3) & (exit 3) & wait -n; echo $?; wait; echo $?; kill -l 15; kill -l TERM

trap 'echo usr' USR1; kill -USR1 $$; (trap 'echo in' TERM; kill -TERM $BASHPID; echo after); trap -p USR1; trap '' USR1; kill -USR1 $$; echo alive; trap - USR1; trap

set -o posix; f() { echo a; }; x=1 :; echo $x; set +o posix; x=2 :; echo $x

[[ 'a1 b' =~ ^([a-z])([0-9])\ (.*)$ ]]; echo "${BASH_REMATCH[@]}"; re='x+$'; [[ axx =~ $re ]]; echo ${BASH_REMATCH[0]}; [[ -v re ]]; echo $?; a=(1); [[ -v a[0] && ! -v a[1] ]]; echo $?

f() { local IFS=,; echo "$*"; }; f a b c; OPTIND=1; set -- -a -b val -z rest; while getopts :ab: o; do echo "$o ${OPTARG-}"; done; echo $OPTIND; times | wc -l

trap 'echo A' ERR; f() { eval 'false; echo in'; }; f || echo o; f; echo 'false; echo s' > l; . ./l || echo o; . ./l

trap 'echo A' ERR; f() { trap 'echo B' ERR; false; echo in; }; eval f || echo o; trap -p; f || echo o; trap -p; command eval 'trap "echo C" ERR; false' || echo o; trap -p

f() { trap 'echo B' ERR; false; echo in; }; eval f || echo o; trap -p; false

set -e; eval 'false; echo in' || echo o; ! eval 'false; echo in'; eval 'set +e; false; echo in' || echo o; echo $-; false; echo end

eval 'set -e; false; echo in' || echo o; echo $-

! eval 'set -e; false; echo in'; echo $-

eval 'set -e; echo $-' || echo o; echo $-; false; echo end

set -e; eval 'echo $-; set -e; false; echo in' || echo o; echo $-; false; echo end

f() { set -e; false; echo in; }; f || echo o; echo $-; ! f; echo $-; false; echo end

f() { set +e; set -e; false; echo in; }; set -e; f || echo o; echo $-; ! f; echo $-; false; echo end

set -e; ! builtin eval 'false; echo in'; echo 1; ! command eval 'false; echo in'; echo 2; v=eval; ! $v 'false; echo in'; echo 3; ! command $v 'false; echo in'; echo 4

set -e; v=eval; $v 'false; echo in' || echo o; echo 3

set -e; echo 'false; echo in' > l; . ./l || echo o; ! . ./l; if . ./l; then echo y; fi; echo end

echo 'set -e; false; echo in' > l; . ./l || echo o; echo $-

trap 'echo A' ERR; v=eval; ! "$v" false; ! command eval false;  "$v" false || echo o; command eval false || echo o; builtin eval false || echo o; ! builtin eval 'false'; echo end

set -e; if x=$(</nope); then echo y; else echo n; fi; echo end

set -e; x=$(</nope) || echo o; echo end

set -e; echo "$(</nope)"; echo end

set -e; if echo "$(</nope)"; then echo y; fi; echo end

set -e; f() { x=$(</nope); echo in; }; f || echo o; echo end

x=$(</nope); echo $?; echo "[$(</nope)]"; echo $?

set -e; trap 'echo "e $?"' EXIT; eval 'false' > f; cat f

set -e; trap 'echo "e $?"' EXIT; [[ 1 == 2 ]] > f

set -e; trap 'echo "e $?"' EXIT; ((0)) > f

set -e; trap 'echo "e $?"' EXIT; (exit 3) > f

set -e; trap 'echo "e $?"' EXIT; { false; } > f

set -e; trap 'echo "e $?"' EXIT; if true; then false; fi > f

set -e; trap 'echo "e $?"' EXIT; false > f

set -e; trap 'echo "e $?"' EXIT; test a = b > f

set -e; trap 'echo "e $?"' EXIT; true | [[ a = b ]] > f

set -e; trap 'echo "e $?"' EXIT; true | eval false > f

set -e; trap 'echo "e $?"' EXIT; echo 'return 3' > l; . ./l > f

set -e; trap 'echo "e $?"' EXIT; command eval 'false' > f

trap 'echo "E $BASH_COMMAND"' ERR; false > f; [[ a == b ]] > f; ((0)) > f; (exit 3) > f; { false; } > f; eval false > f; cat f

trap 'echo "E $BASH_COMMAND"' ERR; false | (exit 3); echo; true | (exit 3) > f; echo; (exit 3) | (exit 4) ; echo; (exit 3) | false; echo;  true | { false; }; echo; true | { (exit 3); }; echo; true | if true; then false; fi

trap 'echo "E $BASH_COMMAND"' ERR; true | ((0)); echo; true | [[ a == b ]]; echo; [[ a == a ]] | false; echo; false | while false; do :; done | false; echo; echo a |& false; echo; (true | false)

trap 'echo "E $BASH_COMMAND"' ERR; (false); echo; ( (false) ); echo; (true | (false)); echo; (exit 3) > f; echo; true | ( (exit 3) > f ) ; echo; true | ((0)) > f

trap 'echo "D $BASH_COMMAND"' DEBUG; true | (true); { true; } | true; true | ((1)); [[ a == a ]] | (true) > f; echo a |& (cat)

f() { if true; then echo a; fi }; f; { { echo b; } }; if case x in x) true;; esac then echo c; fi; g() { case x in x) echo d;; esac }; g; for i in 1; do { echo e; } done; h() { [[ a ]] }; h; echo $?; !(false); echo $?; if !(false); then echo f; fi; k() { ((1)) }; k; ( { echo g; } ); (echo h) | { cat; }

while { echo a; false; } do :; done; until (true) do :; done; if (true) then echo b; fi; { (echo c) }

sh -c 'echo $SHLVL'; (sh -c 'echo $SHLVL'); (sh -c 'echo $SHLVL'; :); (:; sh -c 'echo $SHLVL'); ( (sh -c 'echo $SHLVL') )

f() { sh -c 'echo $SHLVL'; }; f; (f); (:; f); (f; :); f | cat; f & wait; x=$(f); echo $x; cat <(f)

(true && sh -c 'echo $SHLVL'); (false || sh -c 'echo $SHLVL'); (if true; then sh -c 'echo $SHLVL'; fi); ({ sh -c 'echo $SHLVL'; }); (sh -c 'echo $SHLVL' > /dev/stdout); (sh -c 'echo $SHLVL') > /dev/stdout; (! sh -c 'echo $SHLVL'); (a=1 sh -c 'echo $SHLVL'); (time sh -c 'echo $SHLVL') 2>/dev/null

(sh -c 'echo $SHLVL') & wait; (:; sh -c 'echo $SHLVL') & wait; { sh -c 'echo $SHLVL'; } & wait; { :; sh -c 'echo $SHLVL'; } & wait; true && sh -c 'echo $SHLVL' & wait; (sh -c 'echo $SHLVL') | cat; (:; sh -c 'echo $SHLVL') | cat

(exec sh -c 'echo $SHLVL'); x=$(exec sh -c 'echo $SHLVL'); echo $x; exec sh -c 'echo $SHLVL'

f() { trap 'echo e' EXIT; /bin/echo k; }; (f); x=$(f); echo $x; f | cat; cat <(f); f & wait; (:; f); x=$(:; f); echo $x

row=(p q); row[]=z; echo same line
echo "status $? ${row[*]}"

a=(1 2 3); echo ${a[]}; echo $?

a=(1 2 3); echo "${#a[]}"; echo $?

declare -A m; k=; m[$k]=1; echo $?; echo ${#m[@]}

declare -A m; m[]=1; echo $?

declare -A m; k=; m=([$k]=1 [b]=2); echo $? ${#m[@]}; m+=([""]=3); echo $? ${!m[@]}; echo "[${m[$k]}]"; echo $?; ((m[$k]++)); echo $?; unset "m[$k]"; echo $?; [[ -v m[$k] ]]; echo $?

declare -A m; k=; f() { local -A n=([$k]=1 [q]=2); echo "in $? ${#n[@]}"; }; f; declare -A o=([$k]=1 [z]=2); echo "$? ${#o[@]}"

e=; a=([$e]=1 [2]=3); echo $? "${a[@]}" "${!a[@]}"

typeset -n t; t=(x y); echo $?; declare -p t; t=a; echo $?; declare -p t

declare -n k; k+=(1); echo $?; declare -p k; k=v; echo $?; v=3; echo $k

declare -n m; m[2]=5; echo $?; declare -p m

declare -n r; echo "[$r] $?"; r=5; echo $?; declare -p r; r=x; echo $?; x=1; echo $r

declare -n r; read r <<< 1; echo $?; declare -p r; read r <<< q; echo $?; declare -p r; printf -v r 7; echo $?; declare -p r q

declare -n n; for n in a b; do echo "$n ${!n}"; done; declare -p n; for n in 1 b; do echo "$n"; done; echo $?

echo "${!nope}"; echo no

r=; echo "[${!r}]"; echo $?; r=1x; echo "[${!r}]"; echo $?; r='a b'; echo "[${!r}]"; echo no

m=1; unset -n m; echo "[$m]"; declare -n r=m; unset -n r; echo "[$r][$m]"; a=(1 2); unset -n a; echo "${a[@]}"; unset -n 'a[0]'; echo $? "${a[@]}"; f() { :; }; unset -n f; f; echo $?

declare u; unset -v 'u[1]'; echo $?; s=x; unset 's[1]'; echo $?; unset 's[0]'; echo $? "${s-gone}"; unset 'nothing[2]'; echo $?; unset 'nope[0]'; echo $?

v=1; declare -n nn=v; declare | grep ^nn; declare -p nn; set | grep ^nn; declare -n | grep nn; declare -n mm; declare | grep ^mm; set | grep ^mm

nums=(10 20 30); declare -n mid=nums[1]; mid+=5; echo "${nums[*]}"; mid=7; ((mid += 4)); echo "$mid of ${nums[*]}"; mid=(8 9); echo same line
echo "status $? ${nums[*]}"

declare -n r='a[1]'; r[0]=1; echo $?

declare -A ages=([ann lee]=30 [bo]=41); who='ann lee'; declare -n one='ages["ann lee"]' two='ages[$who]'; echo "$one $two"; two=31; echo "$one"; who=bo; echo "$two"; list=(a b c d); at=1; declare -n el='list[at + 2]'; echo "$el"; el=z; echo "${list[*]}"

ref=1; declare -n ref; echo $? $ref; ref=foo; declare -n ref; echo $? $ref; foo=3; echo $ref

declare -n r=r; echo $?; r=5; echo $?; declare -p r

export r=tmp; e() { env | grep '^[rxy]=' | sort; echo -; }; declare -n r=x; e; x=5; e; r=y; e; declare +n r; e

export v=1; declare -n v; v=t; env | grep ^v=; echo $?; f() { local -n r=q; env | grep ^r=; }; f; export r; f

declare -n r=x; export r; env | grep '^[rx]='; x=2; env | grep '^[rx]='; readonly r; x=3; echo $?; r=4; declare -p x r

x=ab; declare -n r=x; unset r; echo "[$x]"; declare -p r; r=3; echo $x; echo ${r@a} ${r@A}; unset -v r; declare -p x

f() { declare -n r=$1; r[2]=q; r+=(z); }; f lst; declare -p lst; f2() { local lst=(k); f lst; declare -p lst; }; f2

declare -n r=x; r=(1 2); echo ${#r[@]} ${!r[@]} ${!x[@]}; for i in "${!r[@]}"; do echo $i; done; unset 'r[0]'; declare -p x; declare -i r; r=1+1; declare -p x

f() { local a=1 b=$a; echo "[$b]"; }; a=o; f; declare c=1 d=$c; echo "[$d]"; export e=1 g=$e; echo "[$g]"; readonly h=1 i=$h; echo "[$i]"

y=2; x=(a "b c"); f() { local y=1 x=("${x[@]}" $y); declare -p x; }; f; g() { local arr=(a b) n=${#arr[@]} m=(${#arr[@]}); echo $n $m; }; g; h() { local i=0 z=([$i]=a); declare -p z; }; i=1; h; k() { local x=1 y=($x) x=2 w=($x); echo "$y $w $x"; }; k

f() { local x=(1) x=2; declare -p x; }; f; f() { local x=2 x=(1); declare -p x; }; f; declare q=1 q=(2 3) q=4; declare -p q

word='5%#5%#'; for mark in '#' '%'; do echo "${word/$mark/<>} ${word/"$mark"/<>} ${word//$mark/<>} ${word//"$mark"/<>}"; done; echo "${word/\#/<>} ${word/\%/<>}"

path=lib/lib; head='#lib' foot='%lib'; echo "${path/$head/X} ${path/$foot/X} ${path/"$head"/X} ${path//$foot/X}"; odd='a#lib%lib'; echo "${odd/"$head"/X} ${odd//$head/X} ${odd//$foot/X}"; dirs=(libc mylib lib); echo "${dirs[@]/$head/X}" "${dirs[@]/$foot/X}"; void=; sign='#'; echo "${path/$void${sign}lib/X} ${path/$(echo '%lib')/X}"

say() { : inside; }; say first last; echo "1 $_"; { : in braces; }; echo "2 $_"; : kept; (: lost); echo "3 $_"; : kept; : lost | : gone; echo "4 $_"; : base; for n in 7 8; do :; done; echo "5 $_"; : base; for n in 7 8; do : "n$n"; done; echo "6 $_"; : base; [[ x == x ]]; echo "7 $_"; : base; ((3 > 2)); echo "8 $_"; : base; case k in k) ;; esac; echo "9 $_"; : base; case k in k) : chosen ;; esac; echo "10 $_"; : base; if true yes; then :; fi; echo "11 $_"

: a; x=1; echo "[$_]"; : b; x=$(: c); echo "[$_]"; : d; f() { :; }; f; echo "[$_]"; /bin/echo q w; echo "[$_]"; f() { echo "$_"; }; : p; f z; eval ': y'; echo $_; : r & echo $_; declare l=1; echo $_; export l; echo $_; [ a = a ]; echo $_

v="a b"; declare x={$v,c}; echo "<$x>"; export y={$v,c}z q=$v; echo "<$y>$q"; readonly z={a,b}; echo $z; f() { local x={1..3}; echo $x; }; f; declare -a l={a,b}; declare -p l

echo "${v-'}'}"; echo "${v-'a b'}"; echo "${v-'}'x}y"; x=1; echo "${x+'}'}"; echo "${v-"}"}"; echo "${v-\}}"; echo "${v-'a}"; echo "'}"

x=ab; echo "${x%'b'}" "${x%"b"}" "${x#'a}'}" "${x/'a'/'q'}" "${x//'}'/z}"; echo "${x:-'}'}" "${x:+'}'}"

cat <<E
${v-'}'} ${v-'a'} ${v-"q"} ${v:-"}"}
E

IFS=; set -- a b; v1=1 v2=2; p() { printf '<%s>' "$@"; echo; }; p ${!v*}; p ${!v@}; p "${!v*}"; p $*; p $@; p ${*}x; arr=(x y); p ${arr[*]} ; p ${arr[*]/x/z}; IFS=:; p "${!v*}" ${!v*}; p "${arr[*]}" ${arr[*]}

w=keep; for c in '"${w[@]:9}"' '"${w[@]:4}"' '"${w[@]:0:0}"' '"${e[@]:1}"' '"${w[@]:1}"' '"${w[@]: -2}"' '"${w[*]:9}"' '${w[@]:9}'; do eval "set -- $c"; echo "$c $# <$1>"; done

try() { echo "$# star <${*-unset}> <${*+set}> <${*:-empty}> <${*:+full}>"; echo "at <${@:-empty}> <${@:+full}>"; echo bare ${*:-empty} ${*:+full}; }; IFS=; try '' ''; try ''

try() { echo "$# star <${*:-empty}> <${*:+full}> at <${@:-empty}> <${@:+full}>"; }; try '' ''; try ''; pair=('' ''); single=(''); show() { echo "<${pair[*]:-empty}> <${pair[@]:-empty}> <${pair[*]:+full}> <${single[*]:-empty}> <${single[@]:-empty}> <${single[@]:+full}>"; }; show; IFS=; show

x=; echo "${x/#/pre}" "${x/%/post}" "${x/*/none}"; e=; for q in "${u/#/pre}" "${u/%/post}" "${u/*/none}" "${u//*/all}" "${e/*/none}" "${e//*/all}" "${e/a/b}" "${e/#*/x}" "${e/#a/y}"; do echo "[$q]"; done; a=("" b); echo "${a[@]/*/z}"; set -- ""; echo "${@/*/z}" "${1/*/z}" "${2/*/z}"; echo [${u/*/z}] [${e/*/z}]

echo $((7---c)) $c; c=3 n=9; echo $((7---c)) $c; echo $((n-----c)) $n $c; echo $((7- -5)) $((7--5)) $((7++5)) $((n+ ++c)) $(((1)---c)) $((31 - 7---c|10))

c=3; echo $((7--c)); echo $c

c=1 n=2; echo $((--c+++n)); echo on

c=1; echo $((++c--)); echo on; echo $((--c ++)); a=(1 2); echo $((++a[1]--))

printf -v x 'a%cb' ''; echo "[$x]"; printf 'a%cb' '' | od -c

(trap 'echo t1; : ${gone?}; echo no' EXIT; exit 3); echo "a $?"; (set -u; trap 'echo t2; echo $gone; echo no' EXIT; exit 3); echo "b $?"; (set -e; trap 'echo t3; false; echo no' EXIT; exit 3); echo "c $?"; (trap 'echo t4; exit 5; echo no' EXIT; exit 3); echo "d $?"

trap 'echo a; echo ${y?gone}; echo b' EXIT; exit 4

cd /; cd ""; echo "$OLDPWD $PWD"; cd /tmp; cd ""; echo "$OLDPWD $PWD"

echo $BASH_SUBSHELL | cat; f() { echo $BASH_SUBSHELL $1; }; f $BASH_SUBSHELL | cat; true | f $BASH_SUBSHELL; echo $BASH_SUBSHELL & wait; f $BASH_SUBSHELL & wait; cat <<< $BASH_SUBSHELL | cat; { echo $BASH_SUBSHELL; } | cat; (echo $BASH_SUBSHELL) | cat; eval 'echo $BASH_SUBSHELL' | cat

sh -c 'exit 6' | (exit 4); : $((2 / 0)); echo same line
echo "status $? pipe ${PIPESTATUS[*]}"

trap '' TERM; trap 'echo e' ERR; trap 'echo r' RETURN; (trap -p); trap -p | cat; x=$(trap -p); echo "$x"; (trap - ERR; trap -p)

trap 'echo e' ERR; trap 'echo h' HUP; (trap -p); (trap 'echo i' INT; trap -p); (: ; trap)

for p in 'printf "a\0b\n" > bin' 'printf "\177ELF" > bin' ': > bin' 'printf "\n" > bin' 'printf "#!/nope\n" > bin' 'printf "echo ok \$0\n" > bin'; do eval "$p"; chmod +x bin; ./bin; echo $?; ./bin | cat; echo ${PIPESTATUS[0]}; done

echo p | (cat & wait); echo 1; echo p | { cat & wait; }; echo 2; echo p | { :; cat & wait; }; echo 3; f() { cat & wait; }; echo p | f; echo 4; echo p | ( { cat & wait; } ); echo 5; echo p | if true; then cat & wait; fi; echo 6; echo p | (cat & wait) | cat; echo 7; echo p | { cat & wait; } | cat

echo a > a; (cat & wait) < a; echo 1; { cat & wait; } < a; echo 2; f() { cat & wait; }; f < a; echo 3; { (cat & wait); } < a; echo 4; ( (cat & wait) < a ); echo 5; { :; } < a; cat & wait; echo 6; while cat & wait; false; do :; done < a; echo 7; { f; } < a; echo 8; ( { cat & wait; } ) < a; echo 9; ( f ) < a

echo a > a; exec < a; cat & wait; echo 1; (cat & wait); echo 2; { cat & wait; }

echo a > a; exec < a; (cat & wait); echo 1; { cat & wait; }

echo a > a; exec < a; { cat & wait; }; echo 1; f() { cat & wait; }; f

echo a > a; { :; } < a; (cat & wait) < a; echo 1; { :; } < a; { cat & wait; } < a

echo q | bash -c 'cat & wait; echo 1; (cat & wait)'; echo 2; echo q | bash -c '(cat & wait)'; echo 3;  echo q | bash -c '{ cat & wait; }'

echo a > a; x=$(cat & wait) < a; echo "$x"; x=$( (cat & wait) < a); echo "$x"; x=$(cat < a & wait); echo "$x"; x=$({ cat & wait; } < a); echo "$x"; echo p | { x=$(cat & wait); echo "$x"; }; echo p | (x=$(cat & wait); echo "$x")

echo a > a; cat <(cat & wait) < a; echo 1; { cat <(cat & wait); } < a; echo p | cat <(cat & wait)

echo a > a; read x < a; cat & wait; echo 1; { read x; cat & wait; } < a; echo 2; { cat a; cat & wait; } < a; echo 3; { { :; } < a; cat & wait; } < a; echo 4; { { :; } < a; { cat & wait; }; } < a

f() { export x; }; x=t f; echo ${x-U}; g() { x=2 export x; echo $x; }; x=1 g; echo ${x-U}; unset x; h() { export x=3; }; x=1 h; echo ${x-U}; unset x; k() { x=2 export x=4; echo $x; }; x=1 k; echo ${x-U}; unset x; l() { readonly x; }; x=5 l; echo ${x-U}

g() { x=2 export x; echo $x; }; g; echo ${x-U}; x=2 export x; echo ${x-U}; unset x; x=2 export y=$x; echo "$y ${x-U}"; x=2 declare -x x; echo ${x-U}; g() { x=2 declare -x x; echo ${x-U}; }; g; echo ${x-U}; unset x;  x=2 readonly x; echo ${x-U}

f() { local x=0; unset x; export x=e; echo $x; }; x=t f; echo ${x-u}; f() { local x=0; unset x; echo ${x-u}; x=q; echo $x; }; x=t f; echo ${x-u}; x=g; x=t f; echo $x; f() { unset x; echo ${x-u}; x=q; }; x=t f; echo $x

f() { local v; v=2; unset v; echo ${v-U}; }; v=g; v=1 f; echo $v; f() { local v=3; unset v; echo ${v-U}; }; v=1 f; echo $v

a[0]=1 true; echo $?; a[0]=1 /bin/true; echo $?; f() { echo ran; }; a[0]=1 f; echo $? ${a-U}; a=(1 2) f; echo $? ${a-U}; b[1]=x env | grep ^b

a[0]=1 f() { :; }; set -o posix; a[0]=1 true; echo $?

set -o posix; f() { echo ran; }; a[0]=1 f; echo on

set -E; trap 'echo e' ERR; ( (exit 3) ); echo 1; ( (exit 3); : ); echo 2; ( :; (exit 3) ); echo 3; ( { (exit 3); } ); echo 4; ( ( (exit 3) ) ); echo 5; (sh -c 'exit 3'); echo 6; (true && sh -c 'exit 3'); echo 7; (sh -c 'exit 3'; :); echo 8; (false); echo 9; (exit 3); echo 10; (true && false); echo 11; ( ! true )

set -E; trap 'echo e' ERR; true | (exit 3); echo 1; true | ( (exit 3) ); echo 2; true | (sh -c 'exit 3'); echo 3; true | (true && false); echo 4; true | (false); echo 5; true | ( { false; } ); echo 6; (false) | true; echo 7;  true | { (exit 3); }; echo 8; true | { false; }; echo 9; true | sh -c 'exit 3'; echo 10; x=$(exit 3); echo 11; x=$(false); echo 12; x=$( (exit 3) ); echo 13; x=$(sh -c 'exit 3')

trap 'echo "d $BASH_COMMAND"' DEBUG; trap 'echo err' ERR; false; trap 'echo u' USR1; kill -USR1 $$; trap 'echo x; echo y' EXIT

f() { trap 'echo ret' RETURN; trap 'echo "d $BASH_COMMAND"' DEBUG; echo f; }; f; echo end; trap 'echo "e $BASH_COMMAND"; false' ERR; false; eval false

mkdir -p B/C z/y; touch B/f a; ln -s . B/m; ln -s B k; shopt -s globstar; for p in '**/.' '**/' '**/C' '**/m' '**/m/' 'B/**/.' 'B/**/' 'B/**/C' '?/**/' '?/**' './**/' 'k/**' 'k/**/' '*/**' '**' './**' 'B/**' '**/*' '*/**/*' '**/**' 'B/**/m/**' '[B]/**' 'B/./**' '**/f' '*/' '**/k/**'; do echo "$p:" $p; done

got=$(python3 -c 'import os, signal; signal.signal(2, signal.SIG_DFL); os.kill(os.getpid(), 2)'); echo "never $got"

got=$(sh -c 'kill -s INT $$; echo no'; echo went on); echo "$? $got"

got=$(echo early; kill -s INT "$BASHPID"; echo late); echo "never $got"

got=$( (sh -c 'kill -s INT $$; echo no') ); echo "status $? <$got>"

x=$(:; sh -c 'kill -INT $$'); echo $? $x

got=$(sh -c 'echo out; kill -s INT $$' | tr a-z A-Z); echo "status $? <$got>"

echo $(sh -c 'kill -INT $$'); echo $?

echo $(kill -INT $BASHPID); echo $?

sh -c 'kill -INT $$'; echo $?

(sh -c 'echo ready; kill -s INT $$; echo no'); echo "status $?"

(echo ready; kill -s INT "$BASHPID"; echo no); echo "status $?"

(sh -c 'kill -s INT $$; echo no'; echo second); echo "status $?"

f() { x=$(sh -c 'kill -INT $$'); echo $?; }; f; echo $?

for i in 1 2; do x=$(kill -INT $BASHPID); echo $i $?; done; echo $?

for i in 1 2; do sh -c 'kill -INT $$'; echo $i $?; done; echo $?

while :; do sh -c 'kill -INT $$'; break; done; echo $?

sh -c 'kill -INT $$' || echo or; echo $?

{ sh -c 'kill -INT $$'; echo in; }; echo $?

x=$(sh -c 'kill -INT $$') y=1; echo $? $y

[[ $(sh -c 'kill -INT $$') == a ]]; echo $?

trap 'echo t' INT; x=$(sh -c 'kill -INT $$'); echo $?; x=$(kill -INT $BASHPID; echo in); echo $? $x; sh -c 'kill -INT $$'; echo $?; (sh -c 'kill -INT $$'); echo $?

trap 'echo e $?' EXIT; x=$(sh -c 'kill -INT $$'); echo $?

trap 'echo e $?' EXIT; sh -c 'kill -INT $$'; echo $?

trap 'echo e' EXIT; for s in HUP TERM; do trap 'echo a' $s; trap - $s; done; kill -HUP $$

trap 'echo e' EXIT; trap '' HUP; trap - HUP; trap 'echo e2' EXIT; kill -HUP $$

trap 'echo a' HUP; trap 'echo e' EXIT; (trap - HUP; kill -HUP $BASHPID); echo $?; (trap 'echo e2' EXIT; trap - HUP; kill -HUP $BASHPID); echo $?; kill -HUP $$; trap - HUP; kill -HUP $$

shopt -s extglob dotglob; touch a b .f; mkdir .h dir; for p in '!(a)' '.!(f)' '@(.*)' '!(b)' '+(b)' 'b!(a)' '*!(a)'; do echo "$p:" $p; done; p='!(a)'; echo $p; echo !(a)

shopt -s extglob
touch a b .f; for p in '!(a)' '!(b)' '*(a)' ; do echo "$p:" $p; done; p='!(a)'; echo $p; echo !(a); GLOBIGNORE=b; echo !(a) $p

declare -i d=5; d+=3 sh -c 'echo $d'; d+=3 eval 'echo $d'; d=1+1 sh -c 'echo $d'; f() { echo $d; }; d=2+2 f; declare -u u=a; u=b sh -c 'echo $u'; u+=b eval 'echo $u'

declare -n r=t; t=1; r=5 sh -c 'echo "$r $t"'; r=5 eval 'echo $r $t'; echo $r $t; f() { echo $r $t; }; r=6 f; echo $t; r=7 env | grep '^[rt]='

set -a; declare y; declare -p y; declare -a a; declare -p a; a=(1); declare -p a; a[1]=2; declare -p a; a=5; declare -p a; declare -A m; declare -p m; m[k]=v; declare -p m; m+=foo; declare -p m; b[1]=2; declare -p b; read c <<< 1; declare -p c; mapfile l < /dev/null; declare -p l; read -a k <<< '1 2'; declare -p k; for i in 1; do :; done; declare -p i; printf -v v 1; declare -p v; ((n=1)); declare -p n

printf '%s\n' 'broken() {' '  : "${missing:?not there}"' '}' > part.sh; . ./part.sh; middle() { broken; echo no; }; trap 'echo "src=${BASH_SOURCE[*]} fn=${FUNCNAME[*]} by=$(caller)"' EXIT; middle; echo no

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; echo 'g() { local v=2; echo ${nope?gone}; }; v=5; g q' > lib; f() { local v=1; . ./lib; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; g() { local v=2; exit 3; }; f() { local v=1; eval "g q"; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; g() { local v=2; echo $((1/0)); }; f() { local v=1; eval "g q"; }; set -- a b; f x y z; echo ${v-u}

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; set -e; g() { local v=2; false; }; f() { local v=1; eval "g q"; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; set -e; g() { local v=2; false; }; f() { local v=1; g q; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; g() { local v=2; kill -TERM $$; }; f() { local v=1; g q; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; set -e; echo 'false' > lib; f() { local v=1; . ./lib; }; set -- a b; f x y z

trap 'echo "${FUNCNAME[*]}|${v-u}|$# $1"' EXIT; set -e; f() { local v=1; eval 'eval "false"' > o; }; set -- a b; f x y z

x=1; f() { unset x; echo "[${x-u}]"; }; x=a x=b f; echo $x; f() { local -r x=in; }; x=1; x=b f; echo "$x"

top() { local w; echo "top ${w-none}"; mid; }; mid() { local w; echo "mid ${w-none}"; low; }; low() { local w; echo "low ${w-none}"; }; w=given top; echo "end ${w-none}"

f() { g; }; g() { local x; echo "g [${x-U}]"; h; }; h() { local x; echo "h [${x-U}]"; }; x=v f

f() { local x=1; g; }; g() { local x; echo "g [${x-U}]"; h; }; h() { local x; echo "h [${x-U}]"; }; x=v f; x=2; f

f() { local x; x=5; g; }; g() { local x; echo "g [${x-U}]"; }; x=v f

f() { x=5; g; }; g() { local x; echo "g [${x-U}]"; }; x=v f

f() { local x; g; }; g() { echo "g [${x-U}]"; x=8; }; x=v f; echo ${x-U}

set -e; (cat <(false; echo no)); (cat <(:; false; echo no) | cat); echo $?; eval '(cat <(false; echo in))' || echo or; (cat <(echo a; false; echo no))
'''
def split(block):
    out, cur = [], ''
    for l in block.strip('\n').split('\n'):
        cur += l+'\n'
        if subprocess.run([BASH, '-n', '-c', cur], capture_output=True).returncode == 0 and not l.endswith('\\'): out.append(cur); cur = ''
    assert not cur, cur; return out
def large(n, end):
    """A script of many functions, longer than what the shell keeps as a tree, with calls in the middle and at the end."""
    one = lambda i: (f'# {i}\nf{i}() {{\n  local a=$1 b="${{2:-none $i}}"\n  if [ "$a" = x ]; then\n    echo "f{i} $a $b $LINENO"\n    for k in 1 2; do case $k$a in 1*) h{i} "$k" ;; *) echo ${{a}}$((k*{i})) ;; esac; done\n'
                     f'  elif [[ $a == y* ]]; then f{(i*7+1)%n} x <<< "$b"; fi\n  cat <<E\nhere {i} $a\nE\n  h{i}() {{ echo "h{i} $1 $LINENO"; }}\n}}\n')
    return 'touch ran; h=0\n'+''.join(one(i)+(f'f{i//2} x {i}\n' if i % 97 == 3 else '') for i in range(n))+end
LARGE = [large(700, 'f7 x; f8 y; f8 y; g=f600; $g x; f699 yy; (f5 x; f5() { echo five; }; f5); f5 x; echo $h\nf9() { echo nine; }; f9 | cat; x=$(f10 x); echo "$x"; f11 x & wait; trap "f12 x" EXIT\n')]
# bash loses the first ; behind a here-document in $( ), so `echo b; echo c` would run as one command.
LARGE_REFUSED = ['touch ran; x=$(cat <<E\na\nE\necho b; echo c)\n', 'touch ran; cat <(if true; then cat <<E\na\nE\nfi; echo c)\n', 'touch ran; x=$(if cat <<E\na\nE\nthen echo c; fi)\n', 'touch ran; (set +B); echo {1,2}\n',
    large(700, 'f() { if true; then echo; }\n'), large(700, 'echo "open\n'), large(700, 'f() { enable x; }\n')]
def fuzz(r):
    """A script of random steps with lists, texts, patterns and pipes, in the places where the shell takes shortcuts."""
    v = lambda: r.choice('stu'); n = lambda: r.randrange(-3, 40) if r.random() < .9 else r.randrange(3000)
    t = lambda: r.choice(['a', 'b c', '*', 'x-1', '[z]', '7', '007', 'é', "q'", '\\x', 'ab ab', ':'])
    q = lambda: "'"+t().replace("'", "'\\''")+"'"
    pat = lambda: ''.join(r.choice(['*', '?', 'a', 'b', '[a-c]', '[!7]', '"*"', '$t', '"$s"', '7', '\\*']) for _ in range(r.randrange(1, 4)))
    rex = lambda: r.choice(['a+', '(a|b)c?', '^[0-9]+$', '[[:space:]]', '(.)(.)$', '^(ab ?)+$', '7$', '"$t"', '-'])
    show = 'echo "${!l[@]}|${#l[@]}|${l[@]}|$s|$t|$u|$?"'
    steps = [lambda: f'l[{abs(n())}]={q()}', lambda: f"unset 'l[{abs(n())}]'", lambda: f'l+=({q()} {q()})', lambda: f'l[{abs(n())}]+={q()}', lambda: f'echo "${{l[@]:{n()}:{r.randrange(5)}}}"', lambda: 'l=("${l[@]}")',
             lambda: (lambda x: f'{x}="${x}"{q()}')(v()), lambda: (lambda x: f'{x}=${x}${v()}${{{v()}}}')(v()), lambda: f'{v()}={q()}', lambda: (lambda x: f'{x}="${{{x}}}$(echo "${v()}")"')(v()), lambda: f'{v()}=$(({r.randrange(99)}+1))',
             lambda: f'[[ ${v()} == {pat()} ]]; echo $?', lambda: f'[[ "${v()}" != {pat()} ]]; echo $?', lambda: f'[[ ${v()} =~ {rex()} ]]; echo $? "${{BASH_REMATCH[@]}}"', lambda: f'case ${v()} in {pat()}|{pat()}) echo hit;; {pat()}) echo hat;; esac',
             lambda: f'seq {r.randrange(1, 30)} | {{ '+'; '.join(r.choice(['read a', 'read a b', 'echo "$a"', 'cat | head -n 2', '(read a; echo $a)', 'x=$(head -c 3); echo "$x"', 'while read a; do [ "$a" = 9 ] && break; done']) for _ in range(4))+'; }',
             lambda: f'( {v()}="${v()}"{q()}; l[{abs(n())}]=sub; {show} )', lambda: f'g() {{ local {v()}={q()}; {v()}="${v()}"{q()}; {show}; }}; g']
    # No text ends in \\: as the end of a pattern, bash lets that match behind ? and never behind *, and gsh always.
    # A cut list such as ${l[@]:-1:2} means something else, and head may take more of a pipe than it shows.
    return 'cd /; s=a; t="b c"; u=; l=(p q r)\n'+'\n'.join(re.sub(r'\{l\[@\]:-', '{l[@]: -', r.choice(steps)()) for _ in range(14))+'\n'+show+'\n'
def loop(r):
    """A `while read` on a pipe with a random body, and what it leaves there for the next program."""
    # Not in here, because gsh and bash differ: [[ 2x -gt 1 ]] and `read` into a readonly name, which end gsh, t[$x] without
    # a key, which ends bash, and sums behind one with x=x, which fail in gsh. Under set -u, sums with x='3 b' end them differently.
    v = lambda: r.choice('nmxys'); q = lambda: r.choice(['a', '3', '"$x"', '"$s"', '$y', '"b c"', '$n'])
    sums = lambda: r.choice(['n+1', 'm+1', 'n+x', 'n*2-m', 'x', '$n+1', '${#x}+n', 'n/2', '7%m', 'x>2', 'n+=1', 'm++', 'y=n', '1<<m', 'm==3?1:2'])
    test = lambda: r.choice([f'[ "${v()}" = {q()} ]', f'[ ${v()} -lt 5 ]', '[ -n "$y" ]', '[ -z $s ]', f'[[ ${v()} == *[13]* ]]', '[[ ${#x} -gt 2 ]]', f'(({sums()}))', '[[ -z $y || $x < b ]]', f'[ $n = {r.randrange(6)} ]', 'false', '[ -e /etc/hosts ]'])
    small = lambda: r.choice([f'{v()}=$(({sums()}))', f'{v()}=$(({sums()}))', 'n=$((n+1))', 'n=$((n+1))', 'm=$((m+1))', f'(({sums()}))', f's="$s{r.choice("abc")}$x"', 's+=$x', f'{v()}={q()}', 'l+=("$x")', 'l+=($x)', 't[k$x]=$n', 't[k$y]+=1', 'l[n]=$x', 'y=${x%?}', 'y=${#x}', ': "$x" $n', ':', 'continue']
        + ([r.choice(['break', 'exit 3', 'echo "$x"', 'read s', 'y=$(head -c 1)', 'cat', 'y=$nope', 'x=$((x+1))', 'unset n', 'y=$z', 'break 2', 'sh -c "read a; echo \\$a"', ': > f', '(read y)', 'IFS=:'])]*6 if r.random() < .5 else []))
    def step(d=0):
        k = r.random()
        if k < .5 or d > 1: return small()
        if k < .7: return f'{test()} {r.choice(["&&", "||"])} {small()}'
        if k < .9: return f'if {test()}; then {step(d+1)}; else {step(d+1)}; fi'
        return f'case $x in {r.choice(["a*", "3", "*[0-9]"])}) {step(d+1)};; *) {step(d+1)};; esac'
    text = ''.join(r.choice(['1', '2', '3', '4', '0', '12', 'a', '3 4', '3x', '08', '', ' 5 ', '*', '-1', 'k\\', 'm', 'é'])+'\n' for _ in range(r.randrange(1, 12)))+r.choice(['', '', 'end', '7'])
    script = r.choice(['', '', '', 'set -u; ', 'set -e; ', 'trap : HUP; ', 'n=2x; ', 'readonly y=1; '])+'declare -A t; t[z]=1; l=(z); n=${n:-0}; m=1; s=; x=; '+('' if r.random() < .2 else 'y=${y:-}; ')
    script += f'while {r.choice(["read x", "read x", "read -r x s", "IFS= read -r x", "read x || [ -n \"$x\" ]", "read x && [ \"$x\" != 4 ]", "read -a l"])}; do {"; ".join(step() for _ in range(r.randrange(1, 4)))}; done; echo "$? $n|$m|$s|$x|$y|${{l[@]}}|${{#t[@]}}"'
    if 'set -u' in script: text, script = re.sub(r'\\| ', '', text), script.replace('b c', 'bc')
    return f'printf %s {shlex.quote(text)} | {{ "$SELF" -c {shlex.quote(script)} 2>/dev/null; echo "rc $?"; cat; }}\n'
def late(r):
    """A script that puts random commands into eval, files for source, functions, <( ) and $( ), inside of each other."""
    # bash loses its way behind a << in $( ) and <( ) inside of others, so there is none.
    # No $LINENO, which bash counts in its own way in a $( ) or <( ) of several lines, and no ((, which gsh always takes for a sum.
    names = iter(range(10**6)); quote = shlex.quote; doc = 'cat <<E\n$x here\nE\n:'
    def small(fn, loop):
        n = r.randrange(9)
        return r.choice([f'x={n}', f'x=$((x+{n}))', 'y="$y$x"', 'echo "$x|$y|$#|$1"', 'echo "$x|$y|$#|$1"', 'echo "$?"', 'false', 'true', f'(exit {n})', f'set -- $x {n}', 'shift', '[ $x = 3 ] && echo three', 'echo ${#BASH_SOURCE[@]}', 'read z; echo "z$z"', 'unset y', f'l+=({n}); echo ${{#l[@]}}', doc]
            + ([f'return {n}', '[ $x -gt 5 ] && return', f'local x={n}', 'local y'] if fn else ['f 2>/dev/null', f'return {n} 2>/dev/null']) + (['break', 'continue', '[ $x = 2 ] && break'] if loop else []) + ([f'exit {n}'] if r.random() < .1 else []))
    def some(d, fn, loop): return r.choice(['; ', '\n', '\n\n']).join(step(d, fn, loop) for _ in range(r.randrange(1, 4)))
    def sub(*a): return some(*a).replace(doc, ':')
    def step(d, fn=False, loop=False):
        k = r.randrange(26) if d < 3 else 25
        if k < 4: return ('x=7 ' if r.random() < .1 and not fn else '')+f'eval {quote(some(d+1, fn, loop))}'
        if k < 7: f = f's{next(names)}'; return f'printf %s {quote(some(d+1, fn, loop))} > {f}; {r.choice([".", "source"])} ./{f}{r.choice(["", "", " p q"])}'
        if k == 7: return f'cat <( {sub(d+1, fn, False)}\n)'
        if k == 8: return f'while read a; do x=$((x+1)); echo "$a"; done < <( {sub(d+1, fn, False)}\n)'
        if k == 9: return f'while read a; do\n{some(d+1, fn, True)}\ndone < <(seq {r.randrange(1, 4)})'
        if k == 10: return f'f() {{\n{some(d+1, True, False)}\n}}; f {r.randrange(9)}'
        if k == 11: return f'eval {quote("f() { "+some(d+1, True, False)+chr(10)+"}")}; f a b'
        if k == 12: return f'x=$( {sub(d+1, fn, False)}\n); echo "$? $x"; x=1'
        if k == 13: return f'( {sub(d+1, fn, False)}\n); echo $?'
        if k == 14: return f'if eval {quote(some(d+1, fn, loop))}; then echo aye; else echo "no $?"; fi'
        if k == 15: return f'for x in 1 2; do {some(d+1, fn, True)}\ndone'
        if k == 16: return f'. <( {sub(d+1, fn, False)}\n) >/dev/null 2>&1; echo "$x"' if r.random() < .3 else f'. <(printf %s {quote(some(d+1, fn, loop))})'
        # Only outside of everything: elsewhere bash keeps the pipe open until what is around it ends, and `wait` never does.
        if k == 17 and d == 0: return f'{{ {some(9, fn, loop)}\n}} > >(cat > o{(n := next(names))}); wait; cat o{n}'
        # Both run at the same time, so they can't share an input or a file that f writes.
        if k == 18: return f'cat <( {sub(d+1, fn, False)}\n) <( {sub(d+1, fn, False)}\n) < /dev/null | cat'.replace('read z', ':').replace('f 2>/dev/null', ':')
        if k == 19: return f'( {sub(d+1, fn, False)}\nexit {r.randrange(9)}) > o{(n := next(names))} < /dev/null & wait {"-n" if d == 0 else "$!"}; echo $?; cat o{n}'
        return small(fn, loop)
    # Only commands outside of functions call the f that is there, so none calls itself for ever.
    return r.choice(['', '', '', 'set -e; ', 'set -o pipefail; '])+'x=1; y=; f() { echo "f$#"; }; set -- one two\n'+'\n'.join(some(0, False, False) for _ in range(3))+'\necho "$?|$x|$y|$#|${l[*]}"\n'
# A closed pipe, the table of programs and texts that are read once. A blank line stands between two scripts, ~~ for one inside of them.
CLOSED = r'''
trap 'echo "left with $?" > end' EXIT; { sleep .1; for n in {1..9}; do echo "$n"; sleep .02; done; echo no > no; } | true; echo "first ${PIPESTATUS[*]}"
exec 7> >(:); wait $!; sleep .05; echo gone >&7; echo no > never

exec 7> >(:); wait $!; clean() { echo "cleaning after $?" >> log; echo more >> log; }; trap clean EXIT; say() { local a=1; echo "$a" >&7; echo no >> log; }; false; say; echo no >> log

exec 7> >(:); wait $!; trap 'echo "bye" >&7; echo no > log' EXIT; echo x >&7

exec 7> >(:); wait $!; (echo one >&7; echo no); echo "group $?"; seq 3 | while read n; do echo "$n" >&7; echo no; done; echo "loop ${PIPESTATUS[*]}"; seq 2 | { read n; printf '%s\n' "$n" >&7; echo no; }; echo "braces $?"; echo on

exec 7> >(:); wait $!; v=$(echo kept; pwd >&7; echo no); echo "[$v] $?"; (eval 'echo a >&7; echo no'; echo no); echo $?; printf 'echo b >&7\necho no\n' > part; (. ./part; echo no); echo $?

exec 7> >(:); wait $!; (trap 'echo "inner $?" > inner' EXIT; (exit 3); echo a >&7; echo no); echo "outer $?"; cat inner; (trap 'echo again >&7; echo no' EXIT; echo a >&7); echo $?; ( (echo a >&7); echo "deep $?")

exec 7> >(:); wait $!; (trap '' PIPE; echo a 2> /dev/null >&7; echo "told $?"); (trap 'echo caught' PIPE; echo a 2> /dev/null >&7; echo "then $?"); (trap '' PIPE; trap - PIPE; echo a >&7; echo no); echo $?

exec 7> >(:); wait $!; (cd /there/is/none 2>&7; echo no); echo "cd $?"; (no_such_program 2>&7; echo "program $?"); (echo a > /dev/full; echo "full $?") 2> /dev/null; (echo '' | cat >&7; echo "cat $?"); echo a >&7 & wait $!; echo "behind $?"

exec 7> >(:); wait $!; set -E; trap 'echo "failed $? in $BASH_SUBSHELL"' ERR; (echo a >&7; echo no); true | (echo a >&7); if (echo a >&7); then echo no; else echo "no $?"; fi; (echo a >&7) || echo or; set -e; (echo a >&7); echo no

exec 7> >(:); wait $!; set -o pipefail; for i in 1 2; do (echo "$i" >&7) && break; done; echo "$? $i"; f() { echo a >&7; echo no; }; f | cat; echo "${PIPESTATUS[*]}"; trap 'echo end' EXIT; ulimit -c 0; bash -c 'kill -PIPE $$'; echo "program $?"

exec 7> >(:); wait $!; cat 2>&7 < none; echo "file $?"; no_such_program 2>&7; echo "name $?"; echo text > plain; ./plain 2>&7; echo "right $?"; v=$(no_such_program 2>&7); echo "text $?"; no_such_program 2>&7 & wait $!; echo "behind $?"; (cat 2>&7 < none); echo "group $?"; ({ :; } 2>&7 < none; echo no); echo "braces $?"; ([[ a ]] 2>&7 < none); echo "last $?"; (no_such_program 2>&7); echo "end $?"; echo 2>&7 < none; echo no

set -eE; trap 'echo "err $? $BASH_SUBSHELL" >> log' ERR; echo x | { cat; } > no/file; echo no

set -E; trap 'echo "err $? $BASH_SUBSHELL" >> log' ERR; { echo; } 2> /dev/null > no/file; { echo; } > no/file | cat; seq 2 | while read x; do echo "$x"; done > no/file; for x in 1; do echo; done > no/file & wait

(echo a) > "f$BASH_SUBSHELL"; ( (echo b) > "g$BASH_SUBSHELL"); echo c | (cat) > "h$BASH_SUBSHELL"; { echo d; } > "i$BASH_SUBSHELL"; (echo "$BASH_SUBSHELL") > "$(echo "j$BASH_SUBSHELL")"

mkdir one two; printf '#!/bin/sh\necho "one $*"\n' > one/tool; printf '#!/bin/sh\necho "two $*"\n' > two/tool; chmod +x one/tool two/tool; old=$PATH; PATH=$PWD/one:$old; tool a; tool b > out; hash; (tool c; tool d; hash; hash -r; hash); hash; PATH=$PWD/two:$old tool e; hash; tool f; hash -t tool; PATH=$PWD/two:$old; tool g; hash

mkdir bin; printf '#!/bin/sh\necho "ran $*"\n' > bin/tool; chmod +x bin/tool; old=$PATH; PATH=bin:$old; tool a; hash; hash -t tool; type tool; command -v tool; mkdir -p x/bin; printf '#!/bin/sh\necho "other $*"\n' > x/bin/tool; chmod +x x/bin/tool; cd x; tool b; cd ..; hash | sort

mkdir bin; printf '#!/bin/sh\necho "ran $*"\n' > bin/tool; chmod +x bin/tool; PATH=$PWD/bin:$PATH; tool a < none; echo $?; hash; tool b > "$(hash | wc -l | tr -d ' ')"; ls; hash -d tool; echo $?; hash -d tool; echo $?; hash -r

hash -d nothing; echo $?; hash -p /bin/echo say; say hi; hash -d nothing; echo $?; hash -t say; hash -lt say; (hash -d say; hash -t say; echo $?); hash -l; PATH=$PATH:/none true; hash; PATH=$PATH; hash

cat /dev/null; set +h; ls -d /; hash; echo $?; type ls; set -h; hash -r; ls -d /; hash

mkdir bin; cp "$(command -v true)" bin/tool; PATH=$PWD/bin:$PATH; tool; echo $?; rm bin/tool; tool 2> /dev/null; echo $?; shopt -s checkhash; tool 2> /dev/null; echo $?; hash

mkdir one two; echo text > one/tool; PATH=$PWD/one:$PWD/two:$PATH; tool 2> /dev/null; echo "alone $?"; tool 2> /dev/null > out; echo "file $?"; v=$(tool 2> /dev/null); echo "text $?"; tool 2> /dev/null | cat; echo "pipe ${PIPESTATUS[0]}"; PATH=$PWD/one tool 2> /dev/null; echo "given $?"; hash -r; command -v tool; echo $?; hash tool 2> /dev/null; echo "hash $?"; printf '#!/bin/sh\necho found\n' > two/tool; chmod +x two/tool; tool

readonly PATH; cat /dev/null; PATH=/none cat /dev/null 2> /dev/null; echo $?; PATH=/none echo hi 2> /dev/null; hash; readonly fast=1; export fast; { fast=2 other=3 env | grep -E "^(fast|other)" | sort; } 2> /dev/null; { fast=2 env | grep ^fast; } 2> /dev/null

f() { hash; echo "$PATH"; }; cat /dev/null; PATH=/bin f; hash; cat /dev/null; PATH=/bin echo a > "$(hash | wc -l | tr -d ' ')"; ls; x=1 cat /dev/null; hash

eval 'a=1; b=$((a+1)); echo "$a $b"'; eval 'x=5
~~
echo $x

'; eval ''; echo $?; false; eval '  '; echo $?; false; eval 'y=1'; echo $?; eval 'z=$(echo in)'; echo "$z"; eval 'exit 4; echo no'

f() { eval 'shift; return 3; echo no'; echo no; }; f a b; echo $?; for i in 1 2 3; do eval 'n=$i; continue; echo no'; done; echo $n; while :; do eval 'break'; done; echo $?; eval 'a=(1 2 "3 4"); echo ${#a[@]}; a+=(5); b=${a[2]}'; echo "$b"

printf 'sleep 5 & kill $! && echo stopped; wait $! 2> /dev/null; echo "job $?"; v=7' > part; (. ./part; echo "in $? $v"); echo "out $? $v"; x=$(. ./part; echo "$v"); echo "$x"; (eval "$(cat part)"; exit 3); echo $?; seq 1 | (. ./part); f() { . ./part; }; (f; echo f); echo $?

eval 'echo a; echo b; fi'; echo "$?"; eval 'echo "open'; echo "$?"; eval 'echo() { builtin echo mine; }'; eval 'echo a; test b = c'; echo $?; set -e; eval 'false; echo no'; echo no

set -u; (eval 'echo a; echo $none; echo no'); echo $?; readonly r=1; (eval 'r=2; echo no'); echo $?; eval 'set -f; echo *'; eval 'echo *'; set +f; x='a b'; eval 'set -- $x; echo $#'; eval "$(printf 'echo %s;' {1..40})" | tail -n 1; eval 'printf "%s|" $BASH_COMMAND'

for i in 1 2 3; do printf 'n=%s; echo "$n"\n' $i > part; . ./part; done; seq -f 'x%g=%g' 3000 > many; . ./many; echo "$x1 $x1500 $x3000"; head -c 4096 /dev/zero | tr '\0' ' ' > edge; echo 'echo end' >> edge; . ./edge; . <(for i in 1 2 3; do echo "echo $i"; sleep .01; done)
'''
class Whole(str): """A script that runs from its own file, with two arguments. What the shells complain about counts, but not their words."""
class Mixed(Whole): """A random one, which may have something in it that gsh refuses."""
COMPLAINT = re.compile(rb'(\S*script: |gsh: |\S+: line \d+: )[^\n]*')
def go(shell, script, home):
    d = tempfile.mkdtemp(dir=home); cwd = os.path.join(d, 'w'); os.mkdir(cwd); whole = isinstance(script, Whole)
    f = Path(d, 'script'); f.write_text(script); start = [str(f), 'one', 'two words'] if whole else ['-c', script] if len(script) < 100_000 else [str(f)]
    try: p = subprocess.run([shell, *start], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, timeout=30, env={**os.environ, 'SELF': shell})
    except subprocess.TimeoutExpired: return 'took too long', b'', {}, b''
    files = {str(f.relative_to(cwd)): f.read_bytes() if f.is_file() else None for f in sorted(Path(cwd).rglob('*'))}
    if whole: files = {k: v and COMPLAINT.sub(b'COMPLAINT', v) for k, v in files.items()}; p.stdout = COMPLAINT.sub(b'COMPLAINT', p.stdout)
    return p.returncode, p.stdout.replace(cwd.encode(), b'CWD').replace(d.encode(), b'TOP'), files, p.stderr
home = os.path.realpath(tempfile.mkdtemp()); atexit.register(shutil.rmtree, home, True)
# Python may have set LC_CTYPE.
if sys.platform == 'linux': os.environ['LC_ALL'] = 'C.UTF-8'; os.environ.pop('LC_CTYPE', None)
version = subprocess.run([BASH, '--version'], capture_output=True, text=True).stdout.split('\n')[0]; five = 'version 3' not in version
paragraphs = lambda block: [p.replace('\n~~\n', '\n\n')+'\n' for p in block.strip('\n').split('\n\n')]
seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(10**6); r = random.Random(seed); print('seed', seed)
jobs = split(SAME)+paragraphs(MORE)+(paragraphs(FIVE)+paragraphs(SHARED)+paragraphs(LATE)+paragraphs(ERRORS)+paragraphs(NEW)+paragraphs(CLOSED)+LARGE+[fuzz(r) for _ in range(400)]+[loop(r) for _ in range(400)]+[late(r) for _ in range(600)]
    +[(str if s.startswith('#-c\n') else Whole)(s.removeprefix('#-c\n').strip('\n')+'\n') for s in Path(__file__).with_name('gsh_everyday.txt').read_text().split('\n---\n')]+[s for s in (Mixed(gsh_everyday.script(r)+'\n') for _ in range(200)) if subprocess.run([BASH, '-n', '-c', s], capture_output=True).returncode == 0] if five else [])
# K/N as a second argument runs the Kth of N parts, for several of them at the same time.
if len(sys.argv) > 2: part, parts = map(int, sys.argv[2].split('/')); jobs = jobs[part-1::parts]
def one(s):
    a, b = go(BASH, s, home), go(GSH, s, home)
    # Two jobs can end in another order, and after a <( ) bash itself now and then has the wrong status for `wait $!`.
    for _ in range(3):
        if a[:3] != b[:3]: a = go(BASH, s, home)
    return s, a, a if isinstance(s, Mixed) and b[0] == 2 and b'Nothing was run' in b[3] else b
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, jobs)); ref = list(ex.map(lambda s: (s, go(GSH, s, home)), [l for l in REFUSE.split('\n') if l]+LARGE_REFUSED))
strip = lambda f: {k: (v if v is None or b'No such' not in v and b'no such' not in v else b'?') for k, v in f.items()}
bad = [(s, a, b) for s, a, b in res if a[0:2] != b[0:2] or strip(a[2]) != strip(b[2])]
ran = [(s, x) for s, x in ref if x[0] != 2 or 'ran' in x[2]]
for l in LATE_REFUSED: s = f'touch ran; {l}; touch no2\n'; x = go(GSH, s, home); ref.append((s, x)); ran += [(s, x)] if x[0] != 2 or 'ran' not in x[2] or 'no' in x[2] or 'no2' in x[2] or b'None of it' not in x[3] else []
print(version); print(f'{len(res)} scripts, {len(bad)} different; {len(ref)} refused, {len(ran)} not as they should')
for s, a, b in bad: print('---', s.strip()[-1500:], '\n bash', a[:2], '\n gsh ', b[:2], b[3][:200], '' if strip(a[2]) == strip(b[2]) else (a[2], b[2]))
for s, x in ran: print('--- not refused:', s[-300:], x)
sys.exit(bool(bad or ran))
