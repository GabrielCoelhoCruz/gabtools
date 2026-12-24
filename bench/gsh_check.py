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
touch ran; select x in a; do echo; done
touch ran; time ls
touch ran; coproc ls
touch ran; eval echo
touch ran; source f
touch ran; . f
touch ran; alias a=b
touch ran; shopt -s nullglob
touch ran; mapfile -t a
touch ran; let x=1
touch ran; declare -i x
touch ran; declare -n x=y
touch ran; set -x
touch ran; set -o posix
touch ran; read -t 1 x
touch ran; echo ${x@Q}
touch ran; kill %1
touch ran; trap 'echo' ERR
touch ran; trap 'echo' DEBUG
touch ran; wait -n
touch ran; jobs
touch ran; echo $RANDOM
touch ran; echo ${SECONDS}
touch ran; echo $BASH_VERSION
touch ran; echo ${x@U}
touch ran; echo ${!x*}
touch ran; [[ a == @(a|b) ]]
touch ran; [[ a =~ \w ]]
touch ran; exec 3< f
touch ran; echo a >&-
touch ran; echo 3> f
touch ran; echo 10> f
touch ran; echo a <> f
touch ran; echo $((1+))
touch ran; echo $((08))
touch ran; echo $((5=3))
touch ran; ((1 2))
touch ran; echo "a
touch ran; echo 'a
touch ran; echo `ls
touch ran; if true; then echo a
touch ran; echo a |
touch ran; && echo
touch ran; done
touch ran; (echo a
touch ran; echo )
touch ran; cat <<E
touch ran; case x in x) echo
touch ran; case x in x echo;; esac
touch ran; f() { echo
touch ran; f() echo
touch ran; echo a |& cat
touch ran; cat <(ls)
touch ran; echo >(ls)
touch ran; echo ~root
touch ran; echo $"a"
touch ran; x=(1 2
touch ran; echo ${x
touch ran; echo ${x!}
touch ran; [[ a = ]]
touch ran; [[ a = b
touch ran; return
touch ran; local x=1
touch ran; { trap 'if' EXIT; }
touch ran; printf '%(%Y)T' 1
touch ran; exec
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
# The same for bash 5 only: what 3.2 doesn't have, and scripts in which it has a bug.
FIVE = r'''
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
home = os.path.realpath(tempfile.mkdtemp())
if sys.platform == 'linux': os.environ['LC_ALL'] = 'C.UTF-8'
version = subprocess.run([BASH, '--version'], capture_output=True, text=True).stdout.split('\n')[0]; five = 'version 3' not in version
paragraphs = lambda block: [p.replace('\n~~\n', '\n\n')+'\n' for p in block.strip('\n').split('\n\n')]
jobs = split(SAME)+paragraphs(MORE)+(paragraphs(FIVE) if five else [])
def one(s): return s, go(BASH, s, home), go(GSH, s, home)
with ThreadPoolExecutor(6) as ex: res = list(ex.map(one, jobs)); ref = list(ex.map(lambda s: (s, go(GSH, s, home)), [l for l in REFUSE.split('\n') if l]))
strip = lambda f: {k: (v if v is None or b'No such' not in v and b'no such' not in v else b'?') for k, v in f.items()}
bad = [(s, a, b) for s, a, b in res if a[0:2] != b[0:2] or strip(a[2]) != strip(b[2])]
ran = [(s, x) for s, x in ref if x[0] != 2 or 'ran' in x[2]]
print(version); print(f'{len(res)} scripts, {len(bad)} different; {len(ref)} refused, {len(ran)} not as they should')
for s, a, b in bad: print('---', s.strip(), '\n bash', a[:2], '\n gsh ', b[:2], b[3][:200], '' if strip(a[2]) == strip(b[2]) else (a[2], b[2]))
for s, x in ran: print('--- not refused:', s, x)
sys.exit(bool(bad or ran))
