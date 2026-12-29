"""Everyday scripts for gsh_check.py, put together from pieces: functions with traps and options, lists, here-documents in loops,
jobs, subshells, files with numbers, `source` and `eval`, each inside of the others. `python3 gsh_everyday.py N SEED` prints N of them."""
import random,sys
R=random.Random(0); c=lambda l:R.choice(l); chance=lambda p:R.random()<p
W=['alpha','two words','x*y','','-n','a=b','it\'s','q"q','$HOME','tab\there','/usr/lib/a.so.1','été','%s','\\n','[a]','a;b','#c','~','{a,b}','!']
q=lambda s:"'"+s.replace("'","'\\''")+"'"
k=0
def v():
    global k; k+=1; return c(['item','val','name','out','tmp','res'])+str(k)
def words(n): return ' '.join(q(c(W)) for _ in range(n))
def lines(n): return '\n'.join(c(['key%d=val %d'%(i,i*3) if chance(.6) else '# note %d'%i if chance(.3) else '  indented  %d'%i if chance(.5) else '' ]) for i in range(n))
FAIL=['false','return_code 3','(exit 4)','grep -q zzz /dev/null','[ a = b ]','[[ a == b ]]','((0))','ls /nope/x 2>/dev/null','cat nofile 2>/dev/null','test -d nodir','cd /nope 2>/dev/null','false | true','true | false','! true','sh -c "exit 5"','nosuchcmd 2>/dev/null']
def fail(): return c(FAIL)
def loopsrc(n):
    t=lines(n)
    return c([lambda b:'while IFS= read -r line; do\n%s\ndone <<%s\n%s\nEND'%(b,c(['END',"'END'"]),t),
      lambda b:'while IFS="=" read -r line rest; do\n%s\ndone < <(printf %s)'%(b,q(t.replace('%','')+'\n').replace('\\n','\n')),
      lambda b:'printf "%%s\\n" %s | while read -r line; do\n%s\ndone'%(words(n),b),
      lambda b:'for line in %s; do\n%s\ndone'%(words(n),b),
      lambda b:'cat > data.txt <<END\n%s\nEND\nwhile read -r line || [[ -n $line ]]; do\n%s\ndone < data.txt'%(t.replace('$','').replace('`',''),b),
      lambda b:'arr=(%s)\nfor line in "${arr[@]%s}"; do\n%s\ndone'%(words(n),c(['','','/a/A','%b','#*o','^',':1']),b)])
def body():
    return c(['echo "<$line>"','[[ -z $line ]] && continue\n  echo "${#line} $line"','case $line in\n  \\#*) echo comment ;;\n  *=*) echo "k=${line%%=*} v=${line#*=}" ;;\n  *) echo "other $line" ;;\n  esac','count=$((count + 1))','line=${line//a/A}; printf "%q\\n" "$line"','[ "$line" = "two words" ] && break\n  echo "$line"','if [[ $line =~ ([a-z]+)([0-9]*) ]]; then echo "${BASH_REMATCH[1]}-${BASH_REMATCH[2]}"; fi','list+=("$line")','echo "$line" >> "$LOG"','echo "$(echo "$line" | tr a-z A-Z)"','(count=9; echo "$count$line")','printf "%-12s|\\n" "$line"','echo "$line" >&3'])
MORE=[
 lambda x,y,w,w2,n: f'{x}() {{\n  local dry=0 name= files=()\n  while [ $# -gt 0 ]; do\n    case "$1" in\n      -n|--dry-run) dry=1 ;;\n      --name=*) name=${{1#*=}} ;;\n      --name) name=${{2:?no name}}; shift ;;\n      --) shift; files+=("$@"); break ;;\n      -*) echo "unknown $1" >&2; return 2 ;;\n      *) files+=("$1") ;;\n    esac\n    shift\n  done\n  echo "dry=$dry name=$name n=${{#files[@]}} ${{files[*]-}}"\n}}\n{x} {" ".join(c(["-n","--name="+w,"--name "+w,"plain","-- -n","--bad",w2]) for _ in range(n))} || echo "opts $?"',
 lambda x,y,w,w2,n: f'{x}=$(mktemp -d)\ncleanup_{k}() {{ rm -rf -- "${{{x}:?}}"; }}\ntouch "${x}/a.txt" "${x}/b c.txt"\nfor f in "${x}"/*.{c(["txt","log"])}; do [ -e "$f" ] || continue; b=${{f##*/}}; echo "${{b%.*}} ${{b##*.}}"; done\n(cd "${x}" && find . -type f | sort)\ncleanup_{k}; [ -d "${x}" ] || echo gone',
 lambda x,y,w,w2,n: f'cat > conf{k}.ini <<\'EOI\'\n# comment\nname = demo app\nport=80{n}\n\n[extra]\npath=/a/b=c\nEOI\nwhile IFS= read -r l || [ -n "$l" ]; do\n  l=${{l%%#*}}; l="${{l#"${{l%%[![:space:]]*}}"}}"; l="${{l%"${{l##*[![:space:]]}}"}}"\n  [ -z "$l" ] && continue\n  if [[ $l =~ ^\\[(.+)\\]$ ]]; then sec=${{BASH_REMATCH[1]}}; continue; fi\n  key_=${{l%%=*}}; val_=${{l#*=}}; echo "${{sec:-top}}.${{key_% }}=${{val_# }}"\ndone < conf{k}.ini; unset sec',
 lambda x,y,w,w2,n: f'pids=(); for i in 1 2 3; do ( sleep 0.0$i; echo "job $i" > "job$i.out"; exit $((i % {n})) ) & pids+=($!); done\nbad=0; for p in "${{pids[@]}}"; do wait "$p" || bad=$((bad + 1)); done; cat job*.out; echo "bad=$bad"',
 lambda x,y,w,w2,n: f'cat > hook{k}.sh <<\'EOH\'\n#!/usr/bin/env bash\nset -eu\nwhile read -r old new ref; do\n  case $ref in refs/heads/*) echo "branch ${{ref#refs/heads/}} ${{new:0:7}}" ;; refs/tags/*) echo "tag ${{ref##*/}}" ;; esac\ndone\n[ "${{STRICT-0}}" = 1 ] && exit 3\necho "$0 $#"\nEOH\nchmod +x hook{k}.sh; printf "%s\\n" "000 abcdef123456 refs/heads/main" "000 fff refs/tags/v1.{n}" | {c(["","STRICT=1 "])}./hook{k}.sh {w} || echo "hook $?"',
 lambda x,y,w,w2,n: f'log_{k}() {{ local lvl=$1; shift; printf "[%-5s] %s\\n" "$lvl" "$*" >&2; }}\nrun_{k}() {{ log_{k} RUN "$@"; "$@" || {{ local rc=$?; log_{k} FAIL "$rc"; return "$rc"; }}; }}\nrun_{k} echo {w} 2>&1; run_{k} {c(["false","fn_code 4","test -e nofile","cat /nope/x"])} 2>/dev/null || echo "rc=$?"; {{ run_{k} true; }} 2>&1 | sed "s/ *$//"',
 lambda x,y,w,w2,n: f'retry_{k}() {{ local max=$1 i=1; shift; until "$@"; do (( i >= max )) && return 1; i=$((i + 1)); done; echo "ok after $i"; }}\ntries=0; retry_{k} 5 fn_try {n} || echo "gave up"; tries=0; retry_{k} 2 fn_try 4 || echo "gave up"; tries=0',
 lambda x,y,w,w2,n: f'mkdir -p src{k}/sub; echo one > src{k}/a; echo two > "src{k}/sub/b c"; ln -sf a src{k}/link\ntar -C src{k} -cf - . | (mkdir -p dst{k} && tar -C dst{k} -xf -); (cd dst{k}; find . | sort | tr "\\n" " "); echo; readlink dst{k}/link; cmp src{k}/a dst{k}/a && echo equal; shopt -s nullglob dotglob; all=(src{k}/*); echo "${{#all[@]}}"; shopt -u nullglob dotglob',
 lambda x,y,w,w2,n: f'ver_{k}() {{ local IFS=.; local -a a=($1) b=($2); local i; for ((i = 0; i < 3; i++)); do (( 10#${{a[i]:-0}} > 10#${{b[i]:-0}} )) && {{ echo newer; return; }}; (( 10#${{a[i]:-0}} < 10#${{b[i]:-0}} )) && {{ echo older; return; }}; done; echo equal; }}\nver_{k} 1.{n}.3 1.3.08; ver_{k} 2.0 2; ver_{k} 0.9 0.10',
 lambda x,y,w,w2,n: f'mapfile -t {x} <<< "$(printf "%s\\n" {w} b a)"; IFS=, ; echo "${{{x}[*]}}"; unset IFS; readarray -t -n 2 {x} < <(seq {n}); echo "${{{x}[@]}}"; {x}+=("${{{x}[@]/#/p}}"); echo "${{{x}[@]:1:2}} ${{#{x}[@]}}"; for i in "${{!{x}[@]}}"; do [[ ${{{x}[i]}} == p* ]] && unset "{x}[$i]"; done; echo "${{{x}[@]}}"',
 lambda x,y,w,w2,n: f'exec 5>&1; {x}=$( {{ echo to5 >&5; echo out; echo err >&2; }} 2>&1 | tr a-z A-Z ); exec 5>&-; echo "$({c(["echo a; echo b","printf x\\\\n\\\\n"])}; echo "${{{x}//$\'\\n\'/,}}")"; {{ {y}=$( {{ echo cap; echo er2 >&2; }} 3>&1 1>&2 2>&3 3>&- ); }} 2>&1; echo "y=${y}"',
 lambda x,y,w,w2,n: f'usage_{k}() {{ cat <<-EOU\n\tusage: ${{0##*/}} [-h] ${{1:-cmd}}\n\t  -h  $(echo help | tr a-z A-Z)\n\tEOU\n}}; usage_{k}; usage_{k} {w} | head -n 1',
 lambda x,y,w,w2,n: f'trap \'echo "sub $?"\' EXIT; ( trap \'echo "in $?"\' EXIT; {fail()}; exit {n} ) || echo "or $?"; trap - EXIT',
 lambda x,y,w,w2,n: f'with_{k}() {{ local -r old=$PWD; cd "$1" || return; shift; "$@"; local rc=$?; cd "$old"; return $rc; }}; mkdir -p w{k}; with_{k} w{k} sh -c \'basename "$PWD" | tr 0-9 N; exit {n}\' || echo "with $?"; pushd w{k} >/dev/null; echo "${{#DIRSTACK[@]}}"; popd >/dev/null; [ -d w{k} ] && echo back',
 lambda x,y,w,w2,n: f'{x}={w}; export {x}; bash -c \'echo "child ${{{x}}}"; {x}=changed\'; echo "${x}"; env -i A=1 bash -c \'echo "${{{x}-none}} $A"\'; {x}=tmp bash -c \'echo "${x}"\'; echo "${{{x}}}"; export -n {x}; bash -c \'echo "${{{x}-unset}}"\'',
 lambda x,y,w,w2,n: f'conf_{k}() {{ declare -gA CFG{k}; CFG{k}[host]={w}; CFG{k}[port]=${{1:-80}}; }}; conf_{k} {n}; for key in $(printf "%s\\n" "${{!CFG{k}[@]}}" | sort); do printf "%s=%q\\n" "$key" "${{CFG{k}[$key]}}"; done; [[ -v CFG{k}[host] ]] && echo has; [[ -v CFG{k}[none] ]] || echo "has not"; tmpl="h=@host@ p=@port@"; for key in "${{!CFG{k}[@]}}"; do tmpl=${{tmpl//@$key@/${{CFG{k}[$key]}}}}; done; echo "$tmpl"',
 lambda x,y,w,w2,n: f'lock{k}() {{ mkdir "lck{k}" 2>/dev/null || return 1; trap \'rmdir "lck{k}"\' RETURN; echo locked; {c(["return 0","return 5","false","true"])}; }}; lock{k} || echo "lock $?"; trap - RETURN; [ -d lck{k} ] && echo "still there" || echo free',
 lambda x,y,w,w2,n: f'printf "%s\\0" {w} "b b" c | while IFS= read -r -d "" z; do printf "<%s>" "$z"; done; echo; printf "%s\\0" {w2} x | xargs -0 -n1 echo; mapfile -d "" -t zs < <(printf "%s\\0" 1 {w}); echo "${{#zs[@]}} ${{zs[1]}}"',
 lambda x,y,w,w2,n: f'{x}=0; while read -r a b; do {x}=$(({x} + b)); done <<< $\'a 1\\nb {n}\\nc 3\'; echo "sum ${x}"; awk -v t="${x}" \'BEGIN {{ printf "%d%%\\n", t * 10 }}\'; echo $(( {x} % 2 ? {n} : -{n} )) $(( ({x} << 2) | 1 )) $(( {x} ** 2 > 20 && 1 )); (( {x} -= 1, {x} )) && echo "${x}"',
 lambda x,y,w,w2,n: f'select_{k}() {{ PS3="? "; select it in one two quit; do case $it in quit) break ;; "") echo "bad $REPLY" ;; *) echo "got $it" ;; esac; done; }}; printf "%s\\n" {n} 1 9 3 | select_{k} 2>/dev/null',
 lambda x,y,w,w2,n: f'coproc CP{k} {{ while read -r q; do echo "re:$q"; done; }}; echo {w} >&"${{CP{k}[1]}}"; read -r ans <&"${{CP{k}[0]}}"; echo "$ans"; kill "$CP{k}_PID"; wait "$CP{k}_PID" 2>/dev/null || echo "cp $?"',
 lambda x,y,w,w2,n: f'{x}=({words(n)}); join_{k}() {{ local d=$1 f=${{2-}}; shift 2 || return 0; printf "%s" "$f" "${{@/#/$d}}"; echo; }}; join_{k} ", " "${{{x}[@]}}"; join_{k} ,; in_{k}() {{ local e; for e in "${{@:2}}"; do [[ $e == "$1" ]] && return 0; done; return 1; }}; in_{k} {w} "${{{x}[@]}}" && echo in || echo out; echo "${{{x}[@]: -1}}" "${{{x}[*]:0:1}}"',
 lambda x,y,w,w2,n: f'timeout 0.05 sleep 2 || echo "t $?"; ( sleep 5 & echo $! > pid; wait ) & while [ ! -s pid ]; do sleep 0.01; done; kill "$(cat pid)" 2>/dev/null && echo killed; rm pid; wait $! || echo "w $?"',
 lambda x,y,w,w2,n: f'sum_{k}() {{ local -n out_=$1; local v_; out_=0; for v_ in "${{@:2}}"; do out_=$((out_ + v_)); done; }}; sum_{k} {x} 1 {n} 3; echo "${x}"; rec_{k}() {{ (( $1 <= 1 )) && {{ echo 1; return; }}; echo $(( $1 * $(rec_{k} $(($1 - 1))) )); }}; rec_{k} {n+2}',
 lambda x,y,w,w2,n: f'{x}="$(cat <<EOQ\nline "one" \'$count\'\n  $(printf "%s" {w})\\\\ \\"\nEOQ\n)"; echo "${x}"; echo "${{{x}##*$\'\\n\'}}"; echo "${{{x}^^}}" | head -1; echo ${{#{x}}}',
 lambda x,y,w,w2,n: f'cat > env{k} <<EOF_\nA_{k}={q(w.strip(chr(39)).replace(chr(39),""))}\nB_{k}="x $n y"\nexport C_{k}=3\nEOF_\nset -a; . ./env{k}; set +a; env | grep "^[ABC]_{k}=" | sort; ( . ./env{k}; A_{k}=no ); echo "$A_{k}|$B_{k}"',
 lambda x,y,w,w2,n: f'if out=$({fail()} 2>&1); then echo "fine $out"; else rc=$?; echo "failed $rc ${{out:-empty}}"; fi; out=$(fn_code {n}) || rc=$?; echo "$rc"; ! {fail()}; echo "not $?"; {{ {fail()}; }} || true',
 lambda x,y,w,w2,n: f'diff -u <(echo "$count") <(echo {n}) > d.diff || echo "diff $?"; tail -n 1 d.diff; rm -f d.diff cnt.txt; tee >(wc -c | tr -d " " > cnt.txt) <<< {w} > /dev/null; while [ ! -s cnt.txt ]; do sleep 0.01; done; cat cnt.txt; comm -12 <(printf "a\\nb\\n") <(printf "b\\nc\\n")',
 lambda x,y,w,w2,n: f'{x}={w}; case "${x}" in "$HOME") echo home ;; ?) echo one ;; [[:alpha:]]*[!a-z]*) echo mixed ;; *) echo rest ;; esac; [[ ${x} == *"$count"* || ${x} < b && ! -z ${x} ]] && echo yes{n} || echo no{n}; [ "${x}" -eq 1 ] 2>/dev/null || echo "nan $?"; test -n "${x}" -a "${x}" != b && echo t',
 lambda x,y,w,w2,n: f'set -x; : {w} "$count" 2>/dev/null; set +x; {{ set -x; echo {w2}; local_{k}={n}; set +x; }} 2>&1 | sort | uniq -c | tr -s " "',
 lambda x,y,w,w2,n: f'printf "%s %d %5.2f|%-6s|%06d|%x|%c\\n" {w} {n} 1.{n}5 ab {n} 255 xyz; printf "%b" "a\\tb\\n"; printf "%(%Y)T\\n" 0; printf "%s-" 1 2 3; echo; printf "%*d|%.*s\\n" 5 {n} 2 abcdef; echo -e "x\\ty\\c"; echo; echo -n {w}; echo',
 lambda x,y,w,w2,n: f'g_{k}() {{ return {n}; }}; g_{k}; {x}=$?; g_{k} && : || {y}=$?; echo "${x} ${y}"; if ! g_{k}; then echo "neg $?"; fi; while g_{k}; do :; done; echo "after $?"; unset -f g_{k}; type g_{k} >/dev/null 2>&1 || echo "no g"; command -v echo printf; type -t if cd ls fn_args',
]
def frag(d=0):
    x=v(); y=v(); r=R.randrange(46+len(MORE)); w=q(c(W)); w2=q(c(W)); n=R.randrange(2,5)
    if r>=46: return MORE[r-46](x,y,w,w2,n)
    if r==0: return loopsrc(n)(body())+'\necho "count=$count list=${#list[@]}"'
    if r==1: return f'{x}={w}\necho "${{{x}:-{c(["none","$HOME","$(echo sub)","a b"])}}}" "${{{x}:+set}}" "${{#{x}}}"'
    if r==2: return f'{x}=$({c(["echo "+w,"printf %s "+w,fail()+"; echo after","fn_out "+w,"cat <<E\n"+c(["$count","\\$x","`echo b`"])+"\nE\n"])}){c([""," || echo \"status $?\""])}\necho "{x}=[${x}] $?"'
    if r==3: return f'if {fail()}; then echo yes; else echo "no $?"; fi'
    if r==4: return f'{fail()} || echo "or $?"'
    if r==5: return f'{fail()} && echo and; echo "then $?"'
    if r==6: return f'fn_args {words(n)}'
    if r==7: return f'arr=({words(n)}); arr+=({w}); unset "arr[{R.randrange(3)}]"; echo "${{#arr[@]}} ${{!arr[*]}}"; printf "<%s>" "${{arr[@]{c(["",":1",":0:2","/a/b","%?","^^"])}}}"; echo'
    if r==8: return f'declare -A map=([a]={w} ["b c"]={w2}); for key in "${{!map[@]}}"; do echo "$key=${{map[$key]}}"; done | sort; unset "map[a]"; echo "${{#map[@]}}"'
    if r==9: return f'fn_local {w}; echo "global=$global"'
    if r==10: return f'( {c(["cd /","global=sub","exit 3","set +e; false; echo on","trap \'echo sub exit\' EXIT; echo in","IFS=:; echo \"$*\""])} ){c([" || echo \"sub $?\"","; echo \"$? $global\""," > sub.txt; cat sub.txt"])}'
    if r==11: return f'bg() {{ sleep 0.0{R.randrange(3)}; echo "bg $1" > "bg$1.txt"; return $1; }}\nbg {R.randrange(3)} & p1=$!; bg 0 & p2=$!\nwait "$p1" || echo "p1 $?"; wait "$p2"; echo "p2 $?"; cat bg*.txt'
    if r==12: return f'fn_opts {" ".join(c(["-v","-n 5","-n7","-x","-vq","--","-o "+w,"plain"]) for _ in range(n))}'
    if r==13: return f'exec {{fd}}> fd.txt; echo {w} >&"$fd"; {{ echo two; echo three >&2; }} >&"$fd" 2>&1; exec {{fd}}>&-; cat fd.txt'
    if r==14: return f'{{ echo out; echo err >&2; }} {c(["2>&1 | sort",">o.txt 2>e.txt; cat e.txt o.txt","2>&1 >/dev/null","&> both.txt; cat both.txt","> >(cat) 2>&1; wait","2> >(sed s/^/E:/ >&2) 2>&1"])}'
    if r==15: return f'local_i=0; while ((local_i < {n})); do ((local_i++)) || true; ((local_i == 2)) && {c(["continue","break","echo two"])}; echo "i=$local_i"; done'
    if r==16: return f'cat <<{c(["EOT","-EOT"])}\n{c(["","	"])}v=$count ${{global:-{c(["x","\"y\"","$(echo z)"])}}} $((count * 2)) \\$no `echo tick`\nEOT'
    if r==17: return f'fn_ref arr2 {words(n)}; echo "${{arr2[@]}}"; declare -p arr2'
    if r==18: return f'read -r a b <<< {w}; echo "[$a] [$b]"; IFS=, read -ra parts <<< "x,{c(["y","","a b"])},z,"; echo "${{#parts[@]}} ${{parts[1]}}"'
    if r==19: return f'{x}={w}; {x}="${{{x}#{c(["a*","?","*/","[a-t]","\\$"])}}}"; echo "${{{x}//{c(["a","[a-z]","/","\\\"","\\ "])}/{c(["_","","<&>","\\/"])}}}|${{{x}%{c(["?","*","s","\\\\n"])}}}|${{{x}:1:3}}|${{{x}@Q}}"'
    if r==20: return f'eval "{x}=\\$count; echo \\"ev \\${x}\\""'
    if r==21: return f'printf "%s\\n" {words(n)} | sort | {c(["head -1","tail -n 1","wc -l | tr -d \" \"","paste -sd, -","{ read -r first; echo \"first=$first\"; cat | wc -l; }","fn_stdin"])}'
    if r==22: return f'set -- {words(n)}; echo "$#:$1"; shift; echo "$*|${{*: -1}}"; for a; do echo "arg=$a"; done'
    if r==23: return f'cat > lib{k}.sh <<\'L\'\nlibfn() {{ echo "lib $1 ${{BASH_SOURCE[0]##*/}}"; {c(["return 2","global=lib","local g=1; echo $g","false"])}; }}\n{c(["libvar=1","echo loading","[[ -n ${libvar:-} ]] && return 0","return 1"])}\nL\n. ./lib{k}.sh{c([""," || echo \"src $?\""])}; libfn {w} || echo "libfn $?"'
    if r==24: return f'echo "${{undefined_{k}{c([":-d","-","+x"])}}}" "${{arr[9]:-none}}" "${{1:-first}}"'
    if r==25: return f'if [[ -f data.txt && $(wc -l < data.txt) -gt 1 ]]; then echo big; elif [ -e data.txt ]; then echo small; else echo missing; fi'
    if r==26: return f'fn_code {R.randrange(4)}; echo "rc $?"' if chance(.5) else f'if fn_code {R.randrange(4)}; then echo ok; else echo "bad $?"; fi'
    if r==27: return f'exec 7> seven.txt; echo {w} >&7; exec 7>&-; exec 8< seven.txt; read -r got <&8; exec 8<&-; echo "got $got"'
    if r==28: return f'diff <(printf "a\\nb\\n") <(printf "a\\n{c("bc")}\\n") > /dev/null && echo same || echo "differ $?"'
    if r==29: return f'case {w} in {c(["a*|t*","*[[:space:]]*","-*","\"\"","*\\$*"])}) echo m1 ;{c([";","&",";&"])} *a*) echo m2 ;; *) echo m3 ;; esac'
    if r==30: return f'mkdir -p "d {k}"/{{x,y}}; for f in "d {k}"/*; do echo "$f"; done; (cd "d {k}" && pwd | sed "s,.*/,,"; ls); echo "${{PWD##*/}}" | wc -l'
    if r==31: return f'{x}() {{ echo "nested $FUNCNAME ${{#FUNCNAME[@]}} $1"; {c(["return 1","{ false || return 2; }","echo done","local -r z=$1; echo $z"])}; }}; {x} {w}; echo "r=$?"'
    if r==32: return f'global=$(fn_out "$(fn_out {w})")$(fn_out "${{global:-"$(echo {w2})"}}"); echo "$global"'
    if r==33: return f'declare -i num=$((RANDOM * 0 + {n})); num+=2; echo $num $((num ** 2 % 7)) $(( num > 3 ? num : 0 )); let num-=1; echo "$num"'
    if r==34: return f'mapfile -t rows < <(printf "%s\\n" {words(n)}); echo "${{#rows[@]}} ${{rows[-1]}}"; printf "%s;" "${{rows[@]}}"; echo'
    if r==35: return f'echo {w} | {{ read -r z; echo "z=$z"; exit 3; }}; echo "pipe $? ${{PIPESTATUS[*]}}"'
    if r==36: return f'trap "echo trapped {c(["USR1","again"])}" USR1; kill -USR1 $BASHPID; echo after; trap - USR1'
    if r==37: return f'printf -v {x} "%05d-%s" {n} {w}; echo "${x}"; printf "%s %s\\n" {words(n)}'
    if r==38: return f'({fail()}; echo "cont $?") | cat; echo "s=$?"'
    if r==39: return f'LC_ALL=C sort <<< $\'b\\nA\\na\' | xargs; echo "${{LC_ALL-u}}" | wc -c; X=1 Y=$X env | grep -c "^[XY]="'
    if r==40: return f'fn_stdin <<< {w}; fn_stdin < <(echo {w2}); echo {w} | fn_stdin'
    if r==41: return f'until fn_try {n}; do echo "again $tries"; done; tries=0'
    if r==42: return f'{x}=(${{list[@]+"${{list[@]}}"}} {w}); echo "${{#{x}[@]}}"; IFS=$\'\\n\' sorted=($(printf "%s\\n" "${{{x}[@]}}" | sort)); unset IFS; echo "${{#sorted[@]}}"'
    if r==43: return f'flock_test() {{ ( flock -n 200 || exit 9; echo "have lock"; {c(["exit 3","true"," fn_out x"])} ) 200> my.lock; }}; flock_test; echo "l=$?"'
    if r==44: return f'echo "a$(echo "b$(echo "c\'d\' \\"e\\"" )f")g" "${{global/"$global"/{w}}}" \'$x\'"\'$count\'"'
    return f'select_first() {{ local f; for f in "$@"; do [[ -e $f ]] && {{ echo "$f"; return; }}; done; return 1; }}; select_first nofile /etc/passwd || echo none; select_first a b || echo "none $?"'
def wrap(s,d):
    r=R.randrange(16); n=v()
    if r==0: return f'w_{n}() {{\nlocal global=loc count=7\n{s}\n}}\nw_{n} p1 "p 2"\necho "w=$?"'
    if r==1: return f'(\n{s}\n)\necho "p=$?"'
    if r==2: return f'{n}=$(\n{s}\n)\necho "${{{n}}}" | tail -3'
    if r==3: return f'{{\n{s}\n}} > wrap.txt\ncat wrap.txt'
    if r==4: return f'if true; then\n{s}\nfi'
    if r==5: return f'for turn in 1 2; do\n{s}\n[ "$turn" = 1 ] && continue\necho "turn $turn"\ndone'
    if r==6: return f'{{\n{s}\n}} 2>&1 | sed "s/^/| /"\necho "ps ${{PIPESTATUS[*]}}"'
    if r==7: return f'w_{n}() (\n{s}\n)\nw_{n} || echo "wrapped $?"'
    if r==8 and 'EOT' not in s and 'END' not in s and '\nL\n' not in s and '\nE\n' not in s: return "eval "+q(s)+'\necho "ev=$?"'
    if r==9 and '\nL\n' not in s: return f"cat > part{n}.sh <<'PART'\n{s}\nPART\nsource ./part{n}.sh a1 a2; echo \"sourced $? $#\""
    if r==10: return f'{{\n{s}\n}} & wait $!; echo "bgw=$?"'
    if r==11: return f'w_{n}() {{\nlocal -a arr=(l1 "l 2"); local line\n{s}\n}}\nif w_{n} z; then echo fine; else echo "not $?"; fi'
    return s
HELP='''fn_args() { local i=0 a; for a in "$@"; do i=$((i + 1)); printf '%s:<%s> ' "$i" "$a"; done; echo; }
fn_out() { printf '%s' "[$1]"; }
fn_local() { local global=$1 other; other=${global:-empty}; fn_inner; echo "$global $other"; }
fn_inner() { global+=+; other=changed; }
fn_ref() { local -n ref=$1; shift; ref=("$@" end); }
fn_code() { return "$1"; }
return_code() { return "$1"; }
fn_try() { tries=$((tries + 1)); [ "$tries" -ge "$1" ]; }
fn_stdin() { local l; while IFS= read -r l; do echo "in:$l"; done; }
fn_opts() { local OPTIND=1 OPTARG o v=0; while getopts ":vn:qo:" o; do case $o in v) v=$((v+1)) ;; n|o) echo "$o=$OPTARG" ;; q) echo quiet ;; \\?) echo "bad -$OPTARG" ;; :) echo "need -$OPTARG" ;; esac; done; shift $((OPTIND - 1)); echo "v=$v rest=$*"; }
LOG=log.txt; : > "$LOG"; count=0 tries=0 global=g list=() arr=(); exec 3>&1'''
def script(r):
    """One script, made with the random numbers of `r`."""
    global R,k
    R=r; k=0
    head=c(['set -euo pipefail','set -eu','set -e','set -Eeuo pipefail','set -o pipefail','set -u','','set -e; set -o pipefail'])
    tr=c(['','','trap \'echo "exit $? line-ok"\' EXIT','trap \'rc=$?; echo "cleanup $rc"; rm -f "$LOG"; exit $rc\' EXIT','trap \'echo "ERR $? $BASH_COMMAND"\' ERR','trap \'echo "err $?"\' ERR; trap \'echo bye\' EXIT','trap \'echo "ret ${FUNCNAME[0]-}"\' RETURN'])
    P=[]
    for _ in range(R.randrange(3,7)):
        s=frag()
        for d in range(c([0,0,1,1,2])): s=wrap(s if chance(.6) else s+'\n'+frag(),d)
        P.append(s)
    return '\n'.join(x for x in [head,tr,HELP,*P,'echo "end $count $global $?"'] if x)
if __name__ == '__main__': r=random.Random(int(sys.argv[2])); print('\n---\n'.join(script(r) for _ in range(int(sys.argv[1]))))
