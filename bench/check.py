#!/usr/bin/env python3
"""Compares the tools with the usual ones on real files: do the answers agree, and how long does each take?"""
import atexit, gzip, json, os, random, re, shutil, statistics as st, subprocess, sys, tempfile, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent; B = str(R/'bin')+'/'; H = str(Path.home()); T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(1)
code = sys.argv[1] if len(sys.argv) > 1 else H+'/code'; repo = sys.argv[2] if len(sys.argv) > 2 else code+'/t3code'; RUNS = 5
def run(c, cwd=None):
    t = time.perf_counter(); p = subprocess.run(c, shell=isinstance(c, str), capture_output=True, cwd=cwd, env={**os.environ, 'LC_ALL': 'C'}); return (time.perf_counter()-t)*1e3, p
def race(name, usual, ours, agree, before=lambda: None, cwd=None):
    X = [], []
    for i in range(RUNS):
        for k in ((1, 0) if i % 2 else (0, 1)):  # RUNS is odd, so ours runs last and `agree` sees its files
            before(); X[k].append(run((usual, ours)[k], cwd))
    try: ok = agree(X[0][-1][1], X[1][-1][1])
    except Exception as e: ok = f'ERROR {e!r}'
    a, b = (st.median(x[0] for x in y) for y in X)
    print(f'{name:34} usual {a:7.0f} ms   gabtools {b:7.0f} ms   {a/b:5.1f}x   agree: {ok}   output {len(X[0][-1][1].stdout)} -> {len(X[1][-1][1].stdout)} bytes', flush=True)
print('load', [round(x) for x in os.getloadavg()])
log = T/'log'; log.write_text(''.join(f'{r.randint(1, 9)} GET /api/{r.randint(1, 10**6)} {r.random()*1000:.4f}\n' for _ in range(700_000)))
def clean(): [p.unlink() for p in T.glob('log.gz')]; [p.unlink() for p in T.glob('out.*')]
race('shrink: 20 MB log', ['gzip', '-k', '-6', str(log)], [B+'shrink', str(log)], lambda a, b: gzip.decompress((T/'log.gz').read_bytes()) == log.read_bytes(), clean)
run([B+'shrink', str(log)]) if not (T/'log.gz').exists() else None; os.rename(T/'log.gz', T/'u.gz')
race('shrink -d', f'gzip -dc {T}/u.gz > {T}/out.u', [B+'shrink', '-d', str(T/'u.gz')], lambda a, b: (T/'u').read_bytes() == log.read_bytes(), lambda: (T/'u').unlink(missing_ok=True))
v = sorted(float(l.split()[3]) for l in log.open())
awk = "awk '{s+=$4; if(NR==1||$4<m)m=$4; if($4>x)x=$4} END{printf \"%d %.4f %s %s\", NR, s, m, x}' "+str(log)
race('nums: column of 700k rows', awk, [B+'nums', '-c', '4', str(log)], lambda a, b: (d := {l.split()[0]: float(l.split()[1]) for l in b.stdout.decode().splitlines()}) and abs(d['sum']-sum(v)) < 1e-3 and abs(d['median']-st.median(v)) < 1e-5 and d['min'] == v[0] and d['max'] == v[-1] and d['count'] == len(v))
pic = T/'big.png'; run(['sips', '-z', '3000', '4000', '-s', 'format', 'png', *[str(p) for p in Path(H+'/code').rglob('*.png') if p.stat().st_size > 50_000][:1], '--out', str(pic)])
dims = lambda f: re.findall(r'pixel(?:Width|Height): (\d+)', run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', str(f)])[1].stdout.decode())
race('img: 4000x3000 png to 1200 jpg', ['sips', '-Z', '1200', '-s', 'format', 'jpeg', str(pic), '--out', str(T/'out.s.jpg')], [B+'img', str(pic), '-o', str(T/'out.g.jpg'), '-m', '1200'], lambda a, b: dims(T/'out.g.jpg') == ['1200', '900'], lambda: (T/'out.g.jpg').unlink(missing_ok=True))
js = T/'x.jsonl'; js.write_text(''.join(json.dumps({'id': i, 'user': {'name': f'u{i}', 'tags': ['a', 'b']}, 'n': r.random()})+'\n' for i in range(200_000)))
race('jslook: 200k records', ['jq', '-c', '[paths|map(if type=="number" then "[]" else . end)]|unique', str(js)], [B+'jslook', str(js)], lambda a, b: b.stdout.startswith(b'200000 records, 7 paths') and b'.user.tags[]  string x400000' in b.stdout)
race('files: *.ts', ['fd', '-t', 'f', '-g', '*.ts', code], [B+'files', '-n', '0', '*.ts', code], lambda a, b: sorted(a.stdout.splitlines()) == sorted(b.stdout.splitlines()))
race('weigh', f"find '{code}' -type f -print0 | xargs -0 stat -f %z | awk '{{s+=$1}} END{{print NR, s}}'", [B+'weigh', code], lambda a, b: (int(a.stdout.split()[0]) == int(re.search(rb'in (\d+) files', b.stdout)[1])) or (a.stdout, b.stdout[:60]))
L = log.read_text().splitlines(True)[:200_000]; (T/'a').write_text(''.join(L)); L[::500] = ['changed\n']*len(L[::500]); (T/'b').write_text(''.join(L))
def patches(a, b): (T/'p').write_bytes(b.stdout); return run(f'cp {T}/a {T}/a2 && patch -s {T}/a2 {T}/p && cmp {T}/a2 {T}/b')[1].returncode == 0 and b.returncode == 1
race('dif: 200k lines, applied', ['diff', '-u', str(T/'a'), str(T/'b')], [B+'dif', str(T/'a'), str(T/'b')], patches)
def same_git(a, b):
    s = run(['git', 'status', '--porcelain'], repo)[1].stdout.decode().splitlines(); g = b.stdout.decode()
    h = run(['git', 'log', '-5', '--format=%H %s'], repo)[1].stdout.decode().splitlines()
    return (('clean' in g) if not s else g.splitlines()[1].startswith(f'{len(s)} changed')) and all(x[:8] in g for x in h) or (len(s), g[:300])
race('gitlook', 'git status; git diff --stat HEAD; git log -5', [B+'gitlook'], same_git, cwd=repo)
race('fetch', ['curl', '-sL', 'https://blood-lang.org/llms.txt'], [B+'fetch', 'https://blood-lang.org/llms.txt'], lambda a, b: a.stdout == b.stdout and len(a.stdout) > 100 or b.stderr)
print('load', [round(x) for x in os.getloadavg()])
