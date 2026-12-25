#!/usr/bin/env python3
"""Times each tool against what it replaces, side by side, and checks that the answers agree.

bench.py [CODE_FOLDER] [TRANSCRIPT_FOLDER]    AGENTSTAT_OLD names an earlier build to compare with.
"""
import atexit, os, random, re, shutil, statistics as st, subprocess, sys, tempfile, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent; B = R/'bin'; H = Path.home()
code = sys.argv[1] if len(sys.argv) > 1 else str(H/'code'); logs = sys.argv[2] if len(sys.argv) > 2 else str(H/'.claude/projects')
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(1); RUNS = 7; E = {**os.environ, 'LC_ALL': 'C'}
(T/'words').write_text(''.join(f'{r.getrandbits(64):x}\n' for _ in range(500_000)))
(T/'status').write_text(''.join(f'GET /api/{r.randint(1, 500)} {r.choice([200, 200, 404, 500])}\n' for _ in range(1_000_000)))
def run(c):
    t = time.perf_counter(); p = subprocess.Popen(c, shell=isinstance(c, str), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=E)
    out = p.stdout.read(); err = p.stderr.read(); _, s, u = os.wait4(p.pid, 0); p.returncode = 0
    return (time.perf_counter()-t)*1e3, u.ru_maxrss/1e6, os.waitstatus_to_exitcode(s), out, err
def race(name, sides, same, runs=RUNS):
    for c in sides.values(): run(c)
    X = {k: [] for k in sides}
    for i in range(runs):
        for k in (list(sides) if i % 2 else list(sides)[::-1]): X[k].append(run(sides[k]))
    print(f'\n{name}   answers agree: {same({k: x[0] for k, x in X.items()})}')
    for k, x in X.items():
        t = [a[0] for a in x]; print(f'  {k:28} median {st.median(t):7.0f} ms  ({min(t):.0f}-{max(t):.0f})  {max(a[1] for a in x):5.0f} MB  exit {sorted({a[2] for a in x})}  output {len(x[0][3])} bytes')
equal = lambda o: len({x[3] for x in o.values()}) == 1
print('load', [round(x, 1) for x in os.getloadavg()])
for f in ('status', 'words'):
    race(f'tally: {f}', {'sort | uniq -c | sort -rn': f"sort '{T/f}' | uniq -c | sort -rn", 'tally': [str(B/'tally'), str(T/f)]}, equal)
sides = {'agentstat': [str(B/'agentstat'), '--top', '0', logs], 'python': ['python3', str(R/'bench/agentstat_check.py'), logs]}
if os.environ.get('AGENTSTAT_OLD'): sides['agentstat, before'] = [os.environ['AGENTSTAT_OLD'], '--top', '0', logs]
race('agentstat', sides, equal, 5)
def counted(o):  # look's total against ripgrep's count of every file
    m = re.search(rb'^(\d+) matching lines in (\d+) files', o['look'][3], re.M); n = [int(l.rsplit(b':', 1)[1]) for l in o['rg -c'][3].splitlines()]
    return (int(m[1]), int(m[2])) == (sum(n), len(n)) or f'NO: look {m[1]} in {m[2]}, rg {sum(n)} in {len(n)}'
for p in ('useState', r'export (const|function) \w+', 'TODO', 'import'):
    race(f'look: {p}', {'rg -n': ['rg', '-n', p, code], 'rg -c': ['rg', '-c', p, code], 'look': [str(B/'look'), p, code]}, counted)
print('\nload', [round(x, 1) for x in os.getloadavg()])
