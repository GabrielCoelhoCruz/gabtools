#!/usr/bin/env python3
"""Wall and processor time (the steadier one on a busy machine) of core, gsh and procs beside the macOS tools. core_check.py and gsh_check.py compare the answers."""
import atexit, os, random, resource, shutil, statistics as st, subprocess, tempfile, time
from pathlib import Path
B = str(Path(__file__).resolve().parent.parent/'bin')+'/'; T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(1); RUNS = 5; E = {**os.environ, 'LC_ALL': 'C'}
def race(name, usual, ours, same=True):
    X = [], []
    for i in range(RUNS):
        for k in ((1, 0) if i % 2 else (0, 1)):
            u = resource.getrusage(resource.RUSAGE_CHILDREN); t = time.perf_counter(); p = subprocess.run((usual, ours)[k], capture_output=True, env=E, stdin=subprocess.DEVNULL); w = time.perf_counter()-t; v = resource.getrusage(resource.RUSAGE_CHILDREN); X[k].append((w*1e3, p.stdout, (v.ru_utime+v.ru_stime-u.ru_utime-u.ru_stime)*1e3))
    a, b = (st.median(x[0] for x in y) for y in X)
    c, d = (st.median(x[2] for x in y) for y in X)
    print(f'{name:30} usual {a:7.1f} ms   gabtools {b:7.1f} ms   {a/b:5.1f}x   processor {c:7.1f} and {d:7.1f} ms {c/max(d, .1):5.1f}x', f'  same: {X[0][-1][1] == X[1][-1][1]}' if same else '', flush=True)
print('load', [round(x) for x in os.getloadavg()])
f = str(T/'log'); Path(f).write_text(''.join(f'{r.randint(1, 10**6)}:{r.choice("abc")*r.randint(1, 9)}:{r.random():.6f}\n' for _ in range(700_000))); print('file', os.path.getsize(f)//10**6, 'MB, 700,000 lines')
for a in (['wc', '-l', f], ['wc', f], ['sort', f], ['sort', '-n', f], ['uniq', '-c', f], ['cut', '-d', ':', '-f', '2', f], ['tail', '-n', '1000', f], ['head', '-n', '10', f], ['cat', f]): race('core '+' '.join(a[:-1]), a, [B+'core', *a])
race('core sha256', ['shasum', '-a', '256', f], [B+'core', 'sha256', f])
L = str(T/'lines'); Path(L).write_text('one two\n'*20_000)
for n, s in {'start and print': 'echo hi', 'count to 30,000': 'i=0; while [ $i -lt 30000 ]; do i=$((i+1)); done; echo $i', 'read 20,000 lines': f'n=0; while read a b; do n=$((n+1)); done < {L}; echo $n', 'start 200 programs': 'for i in $(seq 200); do /usr/bin/true; done; echo $?', '100 pipes': 'for i in $(seq 100); do echo $i | cat; done', '1,000 $(echo)': 'for i in $(seq 1000); do x=$(echo $i); done; echo $x'}.items(): race('gsh '+n, ['bash', '-c', s], [B+'gsh', '-c', s])
race('procs', ['ps', 'axo', 'rss,time,comm'], [B+'procs'], False); race('procs :', ['lsof', '-nP', '-iTCP', '-sTCP:LISTEN'], [B+'procs', ':'], False)
