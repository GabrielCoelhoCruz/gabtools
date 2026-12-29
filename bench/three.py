#!/usr/bin/env python3
"""Races gabtools (mine), the tools from the Blood repository (site), Maria's tools (maria) and the usual ones.

Runs on Linux, where all of them build: three.py [--runs N] [--only WORD,WORD] [--json FILE]. Binaries: $MINE, $SITE, $MARIA.
Output goes to a file in memory: through a pipe, the reader would be the slowest part. The answers of the first round are
compared, and that round isn't counted. In every other one, status and size must stay the same. Sides take turns.
With CONTAINER=1 it adds an authority of its own to the system's list, for the job over https. Only do that in a container that
is thrown away after it. The job about ports needs `ss`.
On a machine that others use, --calm CORES --json FILE stops with status 3 at the first job during which other programs took more
than so many cores. FILE has the jobs before it, and the same call again goes on behind them.
"""
import argparse, atexit, collections, sqlite3, gzip, hashlib, math, shutil, struct, zlib, json, os, random, re, resource, statistics as st, subprocess, sys, time
from pathlib import Path
a = argparse.ArgumentParser(); a.add_argument('--runs', type=int, default=9); a.add_argument('--only', default=''); a.add_argument('--json'); a.add_argument('--sides', default=''); a.add_argument('--calm', type=float); A = a.parse_args()
M, S, R = (os.environ.get(k, d) for k, d in (('MINE', '/w/mine'), ('SITE', '/w/site'), ('MARIA', '/w/maria')))
D = os.environ.get('DATA', '/w/data'); os.makedirs(D, exist_ok=True); os.chdir(D); os.environ.update(LC_ALL='C', GIT_PAGER='cat')
r = random.Random(1)
if not os.path.exists('done'):
    with open('log', 'w') as f: f.writelines(f"2026-12-{r.randint(1, 28):02} {r.choice(['GET', 'POST'])} /api/item/{r.randint(1, 10**6)} status={r.choice([200, 404, 500])} ms={r.randint(1, 9000)}\n" for _ in range(700_000))
    with open('words', 'w') as f: f.writelines(f'{r.getrandbits(64):x}\n' for _ in range(1_000_000))
    with open('nums', 'w') as f: f.writelines(f'{r.randint(1, 10**6)} {r.random()*1000:.4f}\n' for _ in range(1_000_000))
    with open('few', 'w') as f: f.writelines(f'GET /api/{r.randint(1, 300)}\n' for _ in range(1_000_000))
    with open('x.jsonl', 'w') as f: f.writelines(json.dumps({'id': i, 'user': {'name': f'u{i}', 'tags': ['a', 'b']}, 'n': r.random()})+'\n' for i in range(200_000))
    L = open('log').read().split('\n')[:200_000]; open('a', 'w').write('\n'.join(L)+'\n'); L[::400] = ['changed']*len(L[::400]); open('b', 'w').write('\n'.join(L)+'\n')
    open('two', 'w').write('one two\n'*20_000)
    subprocess.run('git clone -q --depth 200 https://github.com/cli/cli gitrepo && cd gitrepo && for f in $(ls *.md); do echo x >> $f; done; cd .. && cp -r /w/blood repo && rm -rf repo/.git && git -C repo init -q', shell=True, check=False)
    open('done', 'w').close()
if not os.path.exists('t.csv'):
    q = random.Random(2)
    with open('t.csv', 'w') as f: f.write('id,status,amount\n'); f.writelines(f"{i},{q.choice(['queued', 'done', 'failed'])},{q.randint(1, 10**6)}\n" for i in range(1_500_000))
if not os.path.exists('pic.png'):
    # A picture with soft shapes and some noise.
    W, H = 4000, 3000; q = random.Random(1); noise = bytes(q.randrange(12) for _ in range(65536)); rows = []
    sx = [int(60*math.sin(x/170)) for x in range(W)]; cx = [int(50*math.cos(x/90)) for x in range(W)]
    for y in range(H):
        a, b, o = int(60*math.sin(y/130)), int(50*math.cos(y/210)), y*7919 % 60000; row = bytearray(1+W*3); n = (noise[o:]+noise)[:W]
        row[1::3] = bytes(128+sx[x]+a//2+n[x] & 255 for x in range(W)); row[2::3] = bytes(120+cx[x]+b+n[x] & 255 for x in range(W)); row[3::3] = bytes(110+sx[x]+b//2 & 255 for x in range(W)); rows.append(bytes(row))
    chunk = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    open('pic.png', 'wb').write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))+chunk(b'IDAT', zlib.compress(b''.join(rows), 6))+chunk(b'IEND', b''))
if not os.path.exists('small'):
    os.makedirs('small.new')
    for i in range(40): Path(f'small.new/f{i}.txt').write_text(''.join(f'line {j} of {i} value={j*i%97}\n' for j in range(60)))
    Path('functions.sh').write_text(''.join(f'f{i}() {{\n  local a=$1\n  if [ "$a" = x ]; then\n    echo "f{i} $a"\n  fi\n}}\n' for i in range(3300))+'f7 x\n')
    Path('commands.sh').write_text(''.join(f'a{i%50}=v{i}\n: $a{i%50} word\n' for i in range(10000))+'echo $a7\n'); os.rename('small.new', 'small')
Path('sourced.sh').write_text('i=$((i+1))\n')
# git tools that take care don't trust a repository of somebody else, and hand the call over.
if os.getuid() == 0: subprocess.run(['chown', '-R', '0:0', 'gitrepo'], check=True)
if not os.path.exists('t.toml'):
    q = random.Random(3)
    with open('t.toml', 'w') as f:
        for i in range(90_000): f.write(f'[server.s{i}]\n# number {i}\nhost = "h{q.randint(1, 999)}.example"\nports = [{q.randint(1, 65535)}, {q.randint(1, 65535)}]\nload = {q.random():.4f}\non = {q.choice(["true", "false"])}\n\n')
if not os.path.exists('t.md'):
    # The Markdown and the C of both repositories, joined and repeated.
    def joined(*ends): return b'\n\n'.join(p.read_bytes() for d in ('repo', 'gitrepo') for p in sorted(Path(d).rglob('*')) if p.suffix in ends and p.is_file() and '.git' not in p.parts)
    d = joined('.md'); open('t.md', 'wb').write((d+b'\n\n')*10); d = joined('.c', '.h'); open('t.c', 'wb').write(d[:d.index(b'\n', 400_000)+1]); open('big.c', 'wb').write(d*4)
if not os.path.exists('t.db'):
    q = random.Random(4); c = sqlite3.connect('new.db')
    c.execute('create table people(id integer primary key, name text, city text)'); c.execute('create table orders(id integer primary key, person integer, state text, cents integer, note text)')
    c.executemany('insert into people values(?,?,?)', ((i, f'name {i}', f'city {q.randint(1, 300)}') for i in range(1, 50_001)))
    c.executemany('insert into orders values(?,?,?,?,?)', ((i, q.randint(1, 50_000), q.choice(['queued', 'done', 'failed']), q.randint(1, 10**9), f'{q.getrandbits(160):x}') for i in range(1, 1_400_001))); c.commit(); c.close(); os.rename('new.db', 't.db')
# What packs and unpacks works in memory.
Z = '/dev/shm/three'; shutil.rmtree(Z, ignore_errors=True); os.makedirs(Z+'/in'); shutil.copy('log', Z)
subprocess.run([M+'/shrink', Z+'/log'], stdout=subprocess.DEVNULL); shutil.move(Z+'/log.gz', Z+'/in/log.gz')
def made(name, look): return look(open(f'{Z}/{name}', 'rb').read())
squash = lambda o: re.sub(rb'[ \t]+', b' ', re.sub(rb'^ +', b'', o, flags=re.M))
bag = lambda o: b'\n'.join(sorted(squash(o).split(b'\n')))
def patch_size(o): return (len(re.findall(rb'^\+(?!\+\+ )', o, re.M)), len(re.findall(rb'^-(?!-- )', o, re.M)))
def found(o): m = re.search(rb'^(\d+) matching lines', o, re.M); return int(m[1]) if m else o.count(b'\n')
def stats(o):
    d = dict(l.split()[:2] for l in o.decode().splitlines() if len(l.split()) > 1); return tuple(round(float(d[k]), 2) for k in ('count', 'sum', 'min', 'max', 'mean'))
def shape(o):
    if o[:1] == b'{': return dict(collections.Counter(json.loads(o)))
    return {m[1].decode().replace('[]', '.[]').lstrip('.').replace('..', '.'): int(m[2]) for m in re.finditer(rb'^(\S+)  \S+ x(\d+)', o, re.M) if m[1] != b'.'}
core = lambda *w: {'usual': [w[0], *w[1:]], 'maria': [R+'/bin/bcore', *w], 'mine': [M+'/core', *w]}
AWK = '{s+=$2; if(NR==1||$2<m)m=$2; if($2>x)x=$2} END{printf "count %d\\nsum %.4f\\nmin %s\\nmax %s\\nmean %.6f\\n", NR, s, m, x, s/NR}'
JQ = 'reduce (inputs|paths|map(if type=="number" then "[]" else . end)|join(".")) as $p ({}; .[$p]+=1)'
pipe = lambda s, u, p: ['sh', '-c', f'{s} {p} | {u} -c | {s} -rn']
G = R+'/brep/dist/linux-x86_64/'
def sql(q): return {'usual': ['sqlite3', '-readonly', 't.db', q], 'site': [S+'/bsqlite', 't.db', q], 'mine': [M+'/gabsql', 't.db', q]}
table = lambda o: o.replace(b'\t', b'|')
def color(f): c = ['--color=always', '--style=plain', '--paging=never']; return {'usual': ['batcat', *c, f], 'site': [S+'/bbat', *c, f], 'mine': [M+'/gabcat', '--color=always', f]}
plain = lambda o: hashlib.md5(re.sub(rb'\x1b\[[0-9;]*m', b'', o)).hexdigest()
# Without p: bmd shows a raw HTML comment as a paragraph of text, the others leave it out.
tags = lambda o: collections.Counter(re.findall(rb'<(h[1-6]|li|pre|table|tr|em|strong|del|blockquote)\b', o))
sh = lambda s: {'bash': ['bash', '-c', s], 'dash': ['dash', '-c', s], 'maria': [R+'/bsh.bin', '-c', s], 'mine': [M+'/gsh', '-c', s]}
more = lambda s: {k: v for k, v in sh(s).items() if k != 'dash'}  # what only bash and its like know
file = lambda f: {k: [v[0], f] for k, v in sh('').items()}
def awk(p): return {'usual': ['mawk', p, 'log'], 'site': [S+'/bawk2', p, 'log'], 'mine': [M+'/gabawk', p, 'log']}
def search(p, *o, where='repo'): return {'usual': ['rg', '-n', *o, p, where], 'site': [S+'/bgrep', '-n', *o, p, where], 'maria': [G+'grep', '-n' if os.path.isfile(where) else '-rn', '-E', p, where], 'mine': [M+'/look', p, where]}
J = {
 'search a folder, many hits': (search('import'), None), 'search a folder, few hits': (search('sha256_blocks_raw'), None), 'search a folder, pattern': (search('fn [a-z]+_quiet'), None),
 'search a 36 MB file': (search('status=500 ms=8', where='log'), found),
 'search one small file': (search('value=5', where='small/f7.txt'), found), 'search 40 small files': (search('value=96', where='small'), found),
 'search a log for either of two words': (search('ms=8123|ms=17', where='log'), found),
 'find by name': ({'usual': ['fdfind', '-t', 'f', '-g', '*.blood', 'repo'], 'site': [S+'/bfd', '-t', 'f', '-g', '*.blood', 'repo'], 'maria': [G+'find', 'repo', '-type', 'f', '-name', '*.blood'], 'mine': [M+'/files', '-n', '0', '*.blood', 'repo']}, bag),
 'count equal lines, 300 kinds': ({'usual': pipe('sort', 'uniq', 'few'), 'site': ['sh', '-c', S+"/bawk2 '{n[$0]++} END{for(k in n) print n[k], k}' few | "+S+'/bsort -rn'], 'maria': pipe(R+'/bin/bcore sort', R+'/bin/bcore uniq', 'few'), 'mine': [M+'/tally', 'few']}, bag),
 'count equal lines, all differ': ({'usual': pipe('sort', 'uniq', 'words'), 'site': ['sh', '-c', S+"/bawk2 '{n[$0]++} END{for(k in n) print n[k], k}' words | "+S+'/bsort -rn'], 'maria': pipe(R+'/bin/bcore sort', R+'/bin/bcore uniq', 'words'), 'mine': [M+'/tally', 'words']}, bag),
 'statistics of a column': ({'usual': ['mawk', AWK, 'nums'], 'site': [S+'/bawk2', AWK, 'nums'], 'mine': [M+'/nums', '-c', '2', 'nums']}, stats),
 'shape of 200,000 records': ({'usual': ['jq', '-nc', JQ, 'x.jsonl'], 'site': [S+'/bjq', '-nc', JQ, 'x.jsonl'], 'mine': [M+'/jslook', 'x.jsonl']}, shape),
 'diff, 200,000 lines': ({'usual': ['diff', '-u', 'a', 'b'], 'site': [S+'/bdiff', '-u', 'a', 'b'], 'maria': [R+'/bdiff/out/diff', '-u', 'a', 'b'], 'mine': [M+'/dif', 'a', 'b']}, patch_size),
 'sort words': ({**core('sort', 'words'), 'site': [S+'/bsort', 'words']}, None), 'sort a log': ({**core('sort', 'log'), 'site': [S+'/bsort', 'log']}, None),
 'sort by number': ({**core('sort', '-n', 'nums'), 'site': [S+'/bsort', '-n', 'nums']}, None),
 'count words': ({**core('wc', 'log'), 'site': [S+'/bwc', 'log']}, squash), 'count lines': ({**core('wc', '-l', 'log'), 'site': [S+'/bwc', '-l', 'log']}, squash),
 'uniq -c': (core('uniq', '-c', 'few'), squash), 'cut a field': (core('cut', '-d', ' ', '-f', '3', 'log'), None), 'cat': (core('cat', 'log'), None), 'last 1,000 lines': (core('tail', '-n', '1000', 'log'), None), 'first 10 lines': (core('head', '-n', '10', 'log'), None),
 'sha256': ({'usual': ['sha256sum', 'log'], 'site': [S+'/bhash', '-a', 'sha256', 'log'], 'maria': [R+'/bin/bcore', 'sha256sum', 'log'], 'mine': [M+'/core', 'sha256', 'log']}, lambda o: re.search(rb'[0-9a-f]{64}', o)[0]),
 'git summary': ({'usual': ['sh', '-c', 'cd gitrepo; git status --short; git diff --stat HEAD; git log -5'], 'maria': ['sh', '-c', f'cd gitrepo; {R}/bit/dist/git status --short; {R}/bit/dist/git diff --stat HEAD; {R}/bit/dist/git log -5'], 'mine': [M+'/gitlook', 'gitrepo']}, lambda o: None),
 'folder sizes': ({'usual': ['sh', '-c', 'du -ab repo | sort -rn | head -40'], 'site': [S+'/bdu', '--json', 'repo'], 'mine': [M+'/weigh', 'repo']}, lambda o: None),
 'replace a word': ({'usual': ['sed', 's/status=404/missing/', 'log'], 'site': [S+'/bsed', 's/status=404/missing/', 'log'], 'maria': [R+'/bed/out/sed', 's/status=404/missing/', 'log'], 'mine': [M+'/gabsed', 's/status=404/missing/', 'log']}, None),
 'replace with a pattern': ({'usual': ['sed', '-E', 's/item\\/([0-9]+)/id \\1/', 'log'], 'site': [S+'/bsed', '-E', 's/item\\/([0-9]+)/id \\1/', 'log'], 'maria': [R+'/bed/out/sed', '-E', 's/item\\/([0-9]+)/id \\1/', 'log'], 'mine': [M+'/gabsed', '-E', 's/item\\/([0-9]+)/id \\1/', 'log']}, None),
 'awk: a field where another fits': (awk('$4 == "status=500" {print $3}'), None), 'awk: count by a field': (awk('{n[$2 " " $4]++} END {for (k in n) print n[k], k}'), bag),
 'one field of each record': ({'usual': ['jq', '-r', '.user.name', 'x.jsonl'], 'site': [S+'/bjq', '-r', '.user.name', 'x.jsonl'], 'maria': [R+'/bq/out/jq', '-r', '.user.name', 'x.jsonl'], 'mine': [M+'/gabjq', '-r', '.user.name', 'x.jsonl']}, None),
 'records where it holds': ({'usual': ['jq', '-c', 'select(.n > 0.5)', 'x.jsonl'], 'site': [S+'/bjq', '-c', 'select(.n > 0.5)', 'x.jsonl'], 'maria': [R+'/bq/out/jq', '-c', 'select(.n > 0.5)', 'x.jsonl'], 'mine': [M+'/gabjq', '-c', 'select(.n > 0.5)', 'x.jsonl']}, lambda o: [json.loads(l) for l in o.splitlines()]),
 'CSV: two columns': ({'usual': ['cut', '-d', ',', '-f', '1,3', 't.csv'], 'site': [S+'/bcsv', 'select', 'id,amount', 't.csv'], 'mine': [M+'/gabcsv', 'select', 'id,amount', 't.csv']}, None),
 'CSV: rows where it holds': ({'usual': ['mawk', '-F,', 'NR == 1 || $3 > 500000', 't.csv'], 'site': [S+'/bcsv', 'filter', 'amount', '>', '500000', 't.csv'], 'mine': [M+'/gabcsv', 'filter', 'amount', '>', '500000', 't.csv']}, None),
 'lines of code by language': ({'site': [S+'/blood-loc', 'repo'], 'mine': [M+'/loc', 'repo']}, lambda o: None),
 'fuzzy filter, 1,000,000 lines': ({'usual': ['sh', '-c', 'fzf --literal --filter ab12 < words'], 'site': ['sh', '-c', S+'/bfzf ab12 < words'], 'mine': ['sh', '-c', M+'/pick ab12 < words']}, bag),
 'TOML to JSON': ({'usual': ['python3', '-c', 'import json, sys, tomllib; json.dump(tomllib.load(open("t.toml", "rb")), sys.stdout)'], 'site': [S+'/btoml', 't.toml'], 'mine': [M+'/gabtoml', 't.toml']}, json.loads),
 'TOML: change one value': ({'site': [S+'/btoml', '--set', 'server.s45000.load=1.5', 't.toml'], 'mine': [M+'/gabtoml', '--set', 'server.s45000.load=1.5', 't.toml']}, None),
 'Markdown to HTML': ({'usual': ['cmark-gfm', '-e', 'table', '-e', 'strikethrough', '-e', 'autolink', '-e', 'tasklist', 't.md'], 'site': [S+'/bmd', '--gfm', '--html', 't.md'], 'mine': [M+'/gabmd', '--gfm', '--html', 't.md']}, tags),
 'Markdown for a terminal': ({'site': [S+'/bmd', '--gfm', '--ansi', 't.md'], 'mine': [M+'/gabmd', '--gfm', 't.md']}, lambda o: None),
 'color 400 KB of C': (color('t.c'), plain), 'color 13 MB of C': ({k: v for k, v in color('big.c').items() if k != 'usual'}, plain),
 'SQLite: group and sum': (sql('select state, count(*), sum(cents) from orders group by state order by state'), table),
 'SQLite: top 20': (sql('select id, cents from orders order by cents desc, id limit 20'), table),
 'SQLite: join': (sql('select city, count(*), sum(cents) from orders join people on people.id = person group by city order by city'), table),
 'SQLite: one row by its key': (sql('select id, state, cents, note from orders where id = 700000'), table),
 'pack a 36 MB log': ({'usual': ['sh', '-c', f'rm -f {Z}/log.gz; pigz -k -6 {Z}/log'], 'mine': ['sh', '-c', f'rm -f {Z}/log.gz; {M}/shrink {Z}/log']}, lambda o: made('log.gz', lambda b: hashlib.md5(gzip.decompress(b)).hexdigest())),
 'unpack it': ({'usual': ['sh', '-c', f'pigz -dc {Z}/in/log.gz > {Z}/out'], 'mine': ['sh', '-c', f'rm -f {Z}/in/log; {M}/shrink -d {Z}/in/log.gz && mv {Z}/in/log {Z}/out']}, lambda o: made('out', lambda b: hashlib.md5(b).hexdigest())),
 '4000x3000 PNG to a small JPEG': ({'usual': ['vipsthumbnail', 'pic.png', '-s', '1200', '-o', Z+'/small.jpg'], 'mine': ['sh', '-c', f'rm -f {Z}/small.jpg; {M}/img pic.png -o {Z}/small.jpg -m 1200']}, lambda o: made('small.jpg', lambda b: re.search(rb'\xff\xc0..\x08(.{4})', b, re.S)[1])),
 'shell: start': (sh('echo hi'), None), 'shell: count to 300,000': (sh('i=0; while [ $i -lt 300000 ]; do i=$((i+1)); done; echo $i'), None), 'shell: read 20,000 lines': (sh('n=0; while read a b; do n=$((n+1)); done < two; echo $n $b'), None),
 'shell: start 300 programs': (sh('for i in $(seq 300); do /bin/true; done; echo $?'), None), 'shell: 300 pipes': (sh('for i in $(seq 300); do echo $i | cat; done'), None), 'shell: 3,000 $(echo)': (sh('for i in $(seq 3000); do x=$(echo $i); done; echo $x'), None),
 'shell: start two programs': (sh('/bin/true; /bin/true; echo $?'), None),
 'shell: for over 30,000 words': (sh('n=0; for i in $(seq 30000); do n=$((n+1)); done; echo $n'), None),
 'shell: for ((;;))': (more('for ((i=0;i<30000;i++)); do :; done; echo $i'), None),
 'shell: nested loops with break': (sh('n=0; i=0; while [ $i -lt 200 ]; do j=0; while :; do j=$((j+1)); n=$((n+1)); [ $j -ge 100 ] && break; done; i=$((i+1)); done; echo $n'), None),
 'shell: build a 100 KB string': (sh('s=; i=0; while [ $i -lt 10000 ]; do s="${s}0123456789"; i=$((i+1)); done; echo ${#s}'), None),
 'shell: s+=text, 50,000 times': (more('s=; for ((i=0;i<50000;i++)); do s+=ab; done; echo ${#s}'), None),
 'shell: ${x#} ${x%}': (sh('x=/usr/local/lib/name.tar.gz; i=0; while [ $i -lt 10000 ]; do a=${x#*/}; b=${x%.*}; c=${x##*/}; d=${x%%.*}; i=$((i+1)); done; echo $a $b $c $d'), None),
 'shell: ${x//a/b} ${x:1:3}': (more('x=banana; for ((i=0;i<10000;i++)); do a=${x/a/o}; b=${x//a/o}; c=${x:1:3}; done; echo $a $b $c'), None),
 'shell: case with patterns': (sh('n=0; i=0; while [ $i -lt 20000 ]; do case file$i.txt in *.c|*.h) n=0;; file*9.txt) n=$((n+1));; *) ;; esac; i=$((i+1)); done; echo $n'), None),
 'shell: [[ == ]] and =~': (more('n=0; for ((i=0;i<10000;i++)); do [[ ab$i == ab*7 ]] && ((n++)); [[ ab$i =~ ^ab[0-9]+3$ ]] && ((n++)); done; echo $n'), None),
 'shell: primes below 3,000': (more('c=0; for ((n=2;n<3000;n++)); do p=1; for ((d=2;d*d<=n;d++)); do ((n%d==0)) && { p=0; break; }; done; ((c+=p)); done; echo $c'), None),
 'shell: arrays, 20,000': (more('a=(); for ((i=0;i<20000;i++)); do a+=($i); done; s=0; for x in "${a[@]}"; do ((s+=x)); done; b=("${a[@]}"); echo $s ${#b[@]}'), None),
 'shell: tables, 5,000 keys': (more('declare -A m; for ((i=0;i<5000;i++)); do m[k$i]=$i; done; s=0; for k in "${!m[@]}"; do ((s+=m[$k])); done; echo $s ${#m[@]}'), None),
 'shell: function calls': (sh('f() { r=$(($1+$2)); }; i=0; while [ $i -lt 20000 ]; do f $i 2; i=$((i+1)); done; echo $r'), None),
 'shell: fib 17': (more('fib() { local n=$1; if ((n<2)); then r=$n; return; fi; fib $((n-1)); local a=$r; fib $((n-2)); ((r+=a)); }; fib 17; echo $r'), None),
 'shell: echo 30,000 lines': (sh('i=0; while [ $i -lt 30000 ]; do echo "line $i"; i=$((i+1)); done'), None),
 'shell: printf, four fields': (sh('i=0; while [ $i -lt 10000 ]; do printf "%s %d %5d %s\\n" a $i 7 z; i=$((i+1)); done'), None),
 'shell: $(/bin/true) 100 times': (sh('for i in $(seq 100); do x=$(/bin/true); done; echo $?'), None),
 'shell: $(basename)': (sh('for i in $(seq 100); do x=$(basename /a/b/$i.txt); done; echo $x'), None),
 'shell: cat into while read': (sh('cat two | { n=0; while read -r a b; do n=$((n+1)); done; echo $n; }'), None),
 'shell: eval, 5,000 times': (sh('i=0; while [ $i -lt 5000 ]; do eval "v=$i; i=\\$((i+1))"; done; echo $v'), None),
 'shell: source, 1,000 times': (sh('i=0; while [ $i -lt 1000 ]; do . ./sourced.sh; done; echo $i'), None),
 'shell: read <(echo), 200 times': (more('for ((i=0;i<200;i++)); do read x < <(echo $i); done; echo $x'), None),
 'shell: a script with 3,300 functions': (file('functions.sh'), None),
 'shell: a script with 20,000 commands': (file('commands.sh'), None),
 # Reading ahead on a shared pipe can lose lines to another reader, so gsh buffers only when the loop drains to EOF without external commands.
 'shell: its own input from a pipe': ({k: ['sh', '-c', 'cat two | "$0" "$@"', *v] for k, v in sh('n=0; while read a b; do n=$((n+1)); done; echo $n').items()}, None),
}
# Small commands, the system and the web. What runs, listens and serves here was started for the race.
if not os.path.exists('many'):
    for i in range(3000): os.makedirs(f'many.new/{i%60}', exist_ok=True); Path(f'many.new/{i%60}/{i}.txt').write_text('x'*(i%5000))
    Path('bit').write_bytes(random.Random(5).randbytes(960)); Path('5mb').write_bytes(random.Random(6).randbytes(5 << 20)); Path('50mb').write_bytes(random.Random(7).randbytes(50 << 20))
    Path('names').write_text(''.join(f'w{i}\n' for i in range(3000))); shutil.copy('log', 'log2'); os.rename('many.new', 'many')
KIDS = []; atexit.register(lambda: [k.kill() for k in KIDS])
SERVER = """import http.server, ssl, sys
class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'; disable_nagle_algorithm = True
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
if len(sys.argv) > 2: c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(sys.argv[2]+'.pem', sys.argv[2]+'.key'); s.socket = c.wrap_socket(s.socket, server_side=True)
print(s.server_address[1], flush=True); s.serve_forever()"""
def serve(*a): p = subprocess.Popen([sys.executable, '-c', SERVER, 'race-server', *a], stdout=subprocess.PIPE, text=True); KIDS.append(p); return p.stdout.readline().strip()
PORT = serve(); KIDS += [subprocess.Popen(['sleep', '99999']) for _ in range(300)]
def web(u, *o): return {k: [t, '-s', *o, u] for k, t in (('usual', 'curl'), ('maria', R+'/burl/out/curl'), ('mine', M+'/fetch'))}
def system(usual, words): return {'usual': usual, 'maria': [R+'/bin/bproc', *usual], 'mine': [M+'/procs', *words]}
def fed(n, *w): return {k: ['sh', '-c', f'"$0" "$@" < {n}', *v] for k, v in core(*w).items()}
# The bytes without the places in front, and the names without the headings: each writes those in its own way.
dumped = lambda o: b' '.join(b' '.join(l.split()[1:]) for l in o.splitlines()).split()
listed = lambda o: [l.split()[-1] for l in o.splitlines() if l and not l.startswith(b'total') and not l.endswith(b':')]
J |= {
 'uname': (core('uname', '-s'), None), 'stat of one file': (core('stat', '-c', '%s %n', 'bit'), None), 'realpath': (core('realpath', 'many/1/../2'), None), 'expr': (core('expr', '6', '*', '7'), None),
 'od, 960 bytes': (core('od', '-A', 'x', '-t', 'x1', 'bit'), dumped), 'xargs, 30 times': (fed('names', 'xargs', '-n', '100', 'echo'), None),
 'ls -lR, 3,000 files': (core('ls', '-lR', 'many'), listed), 'du, 3,000 files': (core('du', '-sk', 'many'), None),
 'cksum, 50 MB': (core('cksum', '50mb'), None), 'b2sum, 50 MB': (core('b2sum', '50mb'), None), 'cmp, two equal files': ({k: ['sh', '-c', '"$0" "$@" && echo same', *v] for k, v in core('cmp', 'log', 'log2').items()}, None),
 'who listens on a port': (system(['ss', '-ltnp', f'sport = :{PORT}'], [':'+PORT]), lambda o: PORT.encode() in o), 'find a program by its words': (system(['pgrep', '-af', 'race-server'], ['-f', 'race-server']), lambda o: b'race-server' in o),
 'memory in use': (system(['free'], ['--mem']), lambda o: b'wap' in o), 'uptime and load': (system(['uptime'], ['--uptime']), lambda o: len(re.findall(rb'\d+\.\d\d', o))),
 'small file over http': (web(f'http://127.0.0.1:{PORT}/bit'), None), '5 MB over http to a file': (web(f'http://127.0.0.1:{PORT}/5mb', '-o', Z+'/got'), lambda o: made('got', lambda b: hashlib.md5(b).hexdigest())),
 '50 MB over http to a file': (web(f'http://127.0.0.1:{PORT}/50mb', '-o', Z+'/got'), lambda o: made('got', lambda b: hashlib.md5(b).hexdigest())),
}
if os.environ.get('CONTAINER'):
    ssl = lambda *a: subprocess.run(['openssl', *a], check=True, capture_output=True, cwd=Z)
    ssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=race authority', '-keyout', 'ca.key', '-out', 'ca.pem'); Path(Z+'/ext').write_text('subjectAltName=DNS:localhost\n')
    ssl('req', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=localhost', '-keyout', 'web.key', '-out', 'web.csr'); ssl('x509', '-req', '-in', 'web.csr', '-CA', 'ca.pem', '-CAkey', 'ca.key', '-days', '2', '-extfile', 'ext', '-out', 'web.pem')
    shutil.copy(Z+'/ca.pem', '/usr/local/share/ca-certificates/race.crt'); subprocess.run(['update-ca-certificates'], check=True, capture_output=True)
    J['small file over https'] = (web(f'https://localhost:{serve(Z+"/web")}/bit'), None)
MOVING = ('git summary', 'memory in use', 'uptime and load', 'find a program by its words')  # their size may change
OUT = '/dev/shm/three.out'
class Ran: pass
FILES = ('pack a 36 MB log', 'unpack it', '4000x3000 PNG to a small JPEG', '5 MB over http to a file', '50 MB over http to a file')  # they write files and print little or nothing
def go(c):
    with open(OUT, 'wb') as f, open(OUT+'.err', 'wb') as e:
        u = resource.getrusage(resource.RUSAGE_CHILDREN); t = time.perf_counter(); code = subprocess.run(c, stdout=f, stderr=e, stdin=subprocess.DEVNULL).returncode; w = time.perf_counter()-t; v = resource.getrusage(resource.RUSAGE_CHILDREN)
    p = Ran(); p.returncode = code; p.size = os.path.getsize(OUT)
    return w*1e3, (v.ru_utime+v.ru_stime-u.ru_utime-u.ru_stime)*1e3, p
def others():
    """Seconds of processor time that all programs but this one and what it started have taken."""
    ticks = [int(x) for x in open('/proc/stat').readline().split()[1:9]]; mine = sum(x.ru_utime+x.ru_stime for x in map(resource.getrusage, (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)))
    return (sum(ticks)-ticks[3]-ticks[4])/os.sysconf('SC_CLK_TCK')-mine
out = json.load(open(A.json)) if A.calm and os.path.exists(A.json) else {}; bad = 0; print('load', os.getloadavg(), 'cores', os.cpu_count(), 'runs', A.runs)
print(f'{"job":31}'+''.join(f'{s:>17}' for s in ('usual', 'site', 'maria', 'mine'))+'   mine against the best other')
for name, (sides, view) in J.items():
    if not any(w in name for w in A.only.split(',')) or name in out: continue
    since, busy = time.time(), others() if A.calm else 0
    sides = {k: v for k, v in sides.items() if not A.sides or k in A.sides.split(',')}
    if name.startswith('search a folder'): view = lambda o: found(o) > 0
    X = {k: [] for k in sides}; answers = {}; firsts = {}; changed = []; order = list(sides)
    for i in range(A.runs+1):
        for k in order[i % len(order):]+order[:i % len(order)]:
            w, c, p = go(sides[k])
            if i == 0:
                p.stdout = open(OUT, 'rb').read(); p.stderr = open(OUT+'.err', 'rb').read(); firsts[k] = (p.returncode, p.size); answers[k] = (p.returncode if not name.startswith('diff,') else p.returncode == 1, (view or (lambda o: hashlib.md5(o).hexdigest()))(p.stdout) if p.stdout or name in FILES else 'EMPTY '+p.stderr.decode()[:150], len(p.stdout), found(p.stdout) if name.startswith('search') else '')
            else:
                X[k].append((w, c))
                if (p.returncode, p.size) != firsts[k] and name not in MOVING: changed.append((k, firsts[k], (p.returncode, p.size)))
    m = {k: (st.median(x[0] for x in v), min(x[0] for x in v), max(x[0] for x in v), st.median(x[1] for x in v)) for k, v in X.items()}
    ref = answers.get('usual') or answers.get('bash') or next(iter(answers.values())); wrong = [k for k, x in answers.items() if x[:2] != ref[:2]]; bad += bool(wrong or changed or 'EMPTY' in str(ref[1]) or not ref[0] in (0, True)); out[name] = {k: dict(zip(('median', 'min', 'max', 'cpu'), map(lambda x: round(x, 2), v))) for k, v in m.items()}
    if A.calm:
        share = (others()-busy)/(time.time()-since)
        if share > A.calm: del out[name]; print(f'{name}: others took {share:.1f} cores, so it does not count'); json.dump(out, open(A.json, 'w'), indent=1); sys.exit(3)
    best = min((m[k][0], k) for k in m if k != 'mine') if 'mine' in m and len(m) > 1 else None
    cell = lambda k: f'{m[k][0]:9.1f}/{m[k][3]:<7.1f}' if k in m else ' '*13+'-   '
    print(f'{name:31}'+cell('usual' if 'usual' in m else 'bash')+cell('site' if 'site' in m else 'dash')+cell('maria')+cell('mine')+(f'  {best[0]/m["mine"][0]:5.2f}x {best[1]}' if best else '')+(f'  CHANGED {changed[:3]}' if changed else '')+('' if not wrong else f'  DIFFERENT {wrong}: {[(k, x[0], str(x[1])[:160]) for k, x in answers.items() if k in wrong or x is ref]}')+(f'  hits {[x[3] for x in answers.values()]}' if 'folder' in name and 'search' in name else ''), flush=True)
print(f'{len(out)} jobs, {bad} with different answers. Wall/processor time in ms, medians. In shell jobs the second column is dash.')
if A.json: json.dump(out, open(A.json, 'w'), indent=1)
