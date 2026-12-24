#!/usr/bin/env python3
"""Compares look, files, weigh, tally and nums with rg, fd, find, sort and Python on real folders: tree_check.py FOLDER..."""
import math, os, random, re, statistics, subprocess, sys, tempfile
from pathlib import Path
B = str(Path(__file__).resolve().parent.parent/'bin')+'/'; bad = n = 0; E = {**os.environ, 'LC_ALL': 'C'}
def out(*c): return subprocess.run(c, capture_output=True, env=E).stdout
def say(ok, *what):
    global bad, n; n += 1; bad += not ok
    if not ok: print('DIFFERENT', *what)
for d in sys.argv[1:]:
    for word in ('import', 'TODO', 'fn [a-z]+\\(', '^#', 'zzzqqq'):
        want = sum(int(l.rsplit(b':', 1)[1]) for l in out('rg', '--no-config', '--no-ignore-global', '-c', '--with-filename', word, d).splitlines())
        got = re.search(rb'^(\d+) matching', out(B+'look', word, d), re.M); say(got and int(got[1]) == want, 'look', d, word, got and got[1], want)
    for o in ([], ['-a']):
        want = sorted(out('fd', '--no-global-ignore-file', '-t', 'f', *(['-u'] if o else []), '.', d).splitlines()); got = sorted(out(B+'files', *o, '-n', '0', '*', d).splitlines())
        say(want == got, 'files', o, d, len(want), len(got), list(set(want) ^ set(got))[:4])
    sizes = [os.lstat(os.path.join(p, f)).st_size for p, _, fs in os.walk(d) for f in fs if not os.path.islink(os.path.join(p, f)) and os.path.isfile(os.path.join(p, f))]
    got = out(B+'weigh', d).decode(); m = re.match(r'([\d.]+) (\w+) in (\d+) files', got); unit = 1000 ** ['B', 'KB', 'MB', 'GB', 'TB'].index(m[2])
    say(int(m[3]) == len(sizes) and abs(float(m[1])*unit-sum(sizes)) <= unit, 'weigh', d, got[:60], len(sizes), sum(sizes))
r = random.Random(4); T = Path(tempfile.mkdtemp())
for k, kinds in enumerate((3, 5_000, 10**9)):
    f = T/str(k); f.write_text(''.join(f'{r.choice(["", "same start "])}{r.randrange(kinds)} {r.random()*r.choice([1, 1e6, -5]):.{r.randrange(9)}f}\n' if kinds > 9999 else f'line {r.randrange(kinds)}\n' for _ in range(150_000)))
    want = out('sh', '-c', f"sort {f} | uniq -c | sort -rn"); say(out(B+'tally', str(f)).split() == want.split(), 'tally', kinds); say(out(B+'tally', '-n', '7', str(f)).split() == b'\n'.join(want.split(b'\n')[:7]).split(), 'tally -n', kinds)
v = [r.uniform(-1e6, 1e6) for _ in range(200_000)]; f = T/'n'; f.write_text(''.join(f'x {a!r}\n' for a in v)); g = {l.split()[0]: float(l.split()[1]) for l in out(B+'nums', '-c', '2', str(f)).decode().splitlines()}
say(g['count'] == len(v) and all(abs(g[k]-w) < 2e-6 for k, w in (('sum', math.fsum(v)), ('min', min(v)), ('max', max(v)), ('median', statistics.median(v)), ('mean', statistics.fmean(v)))), 'nums', g)
print(f'{n} comparisons, {bad} different'); sys.exit(bool(bad))
