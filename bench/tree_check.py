#!/usr/bin/env python3
"""Compares look, files, weigh, tally and nums with rg, fd, find, sort and Python: tree_check.py [--seed N] FOLDER...

On the real folders named, and on folders made up here. $BIN is where the tools are, if not in bin.
"""
import atexit, math, os, random, re, shutil, statistics, subprocess, sys, tempfile
from pathlib import Path
B = os.environ.get('BIN', str(Path(__file__).resolve().parent.parent/'bin'))+'/'; FD = shutil.which('fd') or 'fdfind'; SEED = int(sys.argv.pop(sys.argv.index('--seed')+1)) if '--seed' in sys.argv else 4; bad = n = 0; E = {**os.environ, 'LC_ALL': 'C'}
def out(*c): return subprocess.run(c, capture_output=True, env=E).stdout
def say(ok, *what):
    global bad, n; n += 1; bad += not ok
    if not ok: print('DIFFERENT', *what)
for d in (x for x in sys.argv[1:] if x != '--seed'):
    for word in ('import', 'TODO', 'fn [a-z]+\\(', '^#', 'zzzqqq'):
        want = sum(int(l.rsplit(b':', 1)[1]) for l in out('rg', '--no-config', '--no-ignore-global', '-c', '--with-filename', word, d).splitlines())
        got = re.search(rb'^(\d+) matching', out(B+'look', word, d), re.M); say(got and int(got[1]) == want, 'look', d, word, got and got[1], want)
        # Names only, files chosen by name, and lines around matches: line numbers and marks as rg gives them.
        for g in ([], ['-g', '*.md'], ['-g', '*.{json,md}'], ['-g', '!*.md']):
            say(sorted(out(B+'look', '-l', *g, word, d).split()) == sorted(out('rg', '-l', *g, word, d).split()), 'look -l', g, d, word)
        for o in (['-C1'], ['-A3'], ['-B2'], ['-A1', '-B4']):
            want = {}
            for l in out('rg', '-n', '--heading', '--color=never', '--sort=path', '-g', '*.md', *o, word, d).split(b'\n'):
                m = re.match(rb'(\d+)([:-])', l)
                if m: want[name].append(m[1] + m[2])
                elif l and l != b'--': name = l; want[name] = []
            got = {}
            for l in out(B+'look', '-m', '999999', '-n', '999999', '-g', '*.md', *o, word, d).split(b'\n')[:-2]:
                m = re.match(rb'  (\d+)([:-])', l)
                if m: got[name].append(m[1] + m[2])
                elif not l.startswith(b'  '): name = l; got[name] = []
            say(got == want, 'look, lines around', o, d, word)
    # grep's -n takes no number, and a path that isn't there leaves the others.
    plain = out(B+'look', 'import', d)
    for w in (['-n', 'import', d], ['import', d, '-n']): say(out(B+'look', *w) == plain, 'look -n', d, w[0])
    say(out(B+'look', '-in', 'import', d) == out(B+'look', '-i', 'import', d), 'look -in', d)
    r = subprocess.run([B+'look', '-l', 'import', d, d+'/no such file'], capture_output=True, env=E); say(r.stdout == out(B+'look', '-l', 'import', d) and b'no such file' in r.stderr and r.returncode == (0 if r.stdout else 2), 'look, a missing path', d, r.returncode)
    for o in ([], ['-a']):
        want = sorted(out(FD, '--no-global-ignore-file', '-t', 'f', *(['-u'] if o else []), '.', d).splitlines()); got = sorted(out(B+'files', *o, '-n', '0', '*', d).splitlines())
        say(want == got, 'files', o, d, len(want), len(got), list(set(want) ^ set(got))[:4])
    sizes = [os.lstat(os.path.join(p, f)).st_size for p, _, fs in os.walk(d) for f in fs if not os.path.islink(os.path.join(p, f)) and os.path.isfile(os.path.join(p, f))]
    got = out(B+'weigh', d).decode(); m = re.match(r'([\d.]+) (\w+) in (\d+) files', got); unit = 1000 ** ['B', 'KB', 'MB', 'GB', 'TB'].index(m[2])
    say(int(m[3]) == len(sizes) and abs(float(m[1])*unit-sum(sizes)) <= unit, 'weigh', d, got[:60], len(sizes), sum(sizes))
r = random.Random(SEED)
def made(top, folders, files, size):
    """A tree whose names lie around the slash in order, with ignore files and some hidden names."""
    dirs = [top]; top.mkdir()
    for _ in range(folders):
        d = r.choice(dirs)/r.choice(['a', 'a.b', 'a-b', 'a b', 'ab', 'abcdefgh', 'abcdefgh.', 'abcdefghi', 'z', 'é', '.dot', 'B', 'a0', 'out', '日本語'])
        if not d.exists(): d.mkdir(); dirs.append(d)
    for i in range(files):
        f = r.choice(dirs)/(r.choice(['a', 'a.b', 'a-b', 'ab', 'abcdefgh', 'abcdefgh.', 'é', 'z', '.h', 'x']) + r.choice(['', '.log', '.c', '.C', str(i), f'{i}.txt']))
        if not f.exists(): f.write_bytes(b''.join(r.choice([b'plain line\n', b'some needle here\n', b'\n', b'needle needle\n', b'x' * 90 + b'\n']) for _ in range(r.choice([0, 1, 30, size]))) + r.choice([b'', b'needle', b'\0']))
    if r.random() < .6: (top/'.git').mkdir(exist_ok=True)
    for _ in range(r.randrange(4)): (r.choice(dirs)/r.choice(['.gitignore', '.ignore', '.rgignore'])).write_text(r.choice(['*.log\n', 'out\n', '/a\n', '*.c\n!a.c\n', 'ab*/\n', '.dot\n']))
W = Path(tempfile.mkdtemp())
for k in range(60):
    # From what one worker does alone to what needs all of them, by folders, by files and by bytes.
    d = W/str(k); made(d, r.choice([0, 3, 11, 13, 40, 300]), r.choice([0, 1, 9, 60, 99, 130, 700]), r.choice([40, 40, 9000, 60000])); a = str(d)
    low = lambda q: q.lower()
    every = [os.path.join(p, f) for p, _, fs in os.walk(a) for f in fs]
    for o in ([], ['-a']):
        # rg's own list says which files count.
        listed = sorted(out('rg', '--no-config', '--no-ignore-global', '--files', *(['-uu'] if o else []), a).splitlines()); base = len(a)+1
        for g, fits in (('*', lambda q: True), ('*.c', lambda q: q.endswith(b'.c')), ('AB', lambda q: b'ab' in low(q[base:]))):
            want = [q for q in listed if fits(q)]; say(out(B+'files', *o, '-n', '0', g, a).splitlines() == want, 'files, made up', k, o, g)
            if len(want) > 5: say(out(B+'files', *o, '-n', '5', g, a).splitlines()[:5] == want[:5], 'files -n, made up', k, o, g)
        found = {q: open(q, 'rb').read() for q in listed}; hits = {q: sum(b'needle' in l for l in t.split(b'\n')) for q, t in found.items() if b'\0' not in t[:8192]}; hits = {q: c for q, c in hits.items() if c}
        got = out(B+'look', *o, '-n', '999999', 'needle', a); say(got.splitlines()[-1] == b'%d matching lines in %d files' % (sum(hits.values()), len(hits)) + (b', %d shown' % sum(min(c, 5) for c in hits.values()) if any(c > 5 for c in hits.values()) else b''), 'look, made up', k, o, got.splitlines()[-1], sum(hits.values()), len(hits))
        lines = [q for q in got.splitlines()[:-1] if not q.startswith(b'  ')]; say(lines == sorted(hits), 'look, order of files', k, o)
        shown = {}; [shown.setdefault(q, []) for q in lines]; here = None
        for l in got.splitlines()[:-1]:
            if not l.startswith(b'  '): here = l
            elif not l.startswith(b'  ('): shown[here].append(int(l.split(b':')[0]))
        say(all(v == [i for i, l in enumerate(found[q].split(b'\n'), 1) if b'needle' in l][:5] for q, v in shown.items()), 'look, line numbers', k, o)
    size = sum(os.path.getsize(q) for q in every); m = re.match(r'([\d.]+) (\w+) in (\d+) files', out(B+'weigh', a).decode()); unit = 1000 ** ['B', 'KB', 'MB', 'GB', 'TB'].index(m[2]); say(int(m[3]) == len(every) and abs(float(m[1])*unit-size) <= unit, 'weigh, made up', k, m[0], len(every), size)
# Only some folders deep, and folders instead of files, as find has them.
for n in (1, 2, 4):
    q = str(W/'1'); say(sorted(out(B+'files', '-a', '-d', str(n), '-n', '0', '*', q).splitlines()) == sorted(out('find', q, '-maxdepth', str(n), '-type', 'f').splitlines()), 'files -d', n)
    say(sorted(out(B+'files', '-af', '-d', str(n), '-n', '0', '*', q).splitlines()) == sorted(x + b'/' for x in out('find', q, '-mindepth', '1', '-maxdepth', str(n), '-type', 'd').splitlines()), 'files -f -d', n)
# Several roots, also in each other and files, and a folder named in other ways.
a, b = str(W/'1'), str(W/'2'); one = lambda *q: out(B+'files', '-a', '-n', '0', '*', *q).splitlines(); fs = one(a); say(one(a, b) == sorted(fs+one(b)), 'files, two roots'); say(one(a, a) == sorted(fs*2), 'files, a root twice')
if fs: say(one(a, fs[0].decode()) == sorted(fs+fs[:1]), 'files, a folder and a file'); say(one(fs[0].decode()) == fs[:1], 'files, a file')
say(one(a+'/') == fs, 'files, with a slash behind'); say(subprocess.run([B+'files', '-a', '-n', '0', '*'], capture_output=True, cwd=a).stdout.splitlines() == [q[len(a)+1:] for q in fs], 'files, here')
if fs: open(os.path.join(a, 'two\nlines'), 'w').close(); say(out(B+'files', '-a', '-n', '0', '*', a) == b''.join(q+b'\n' for q in sorted(fs+[os.path.join(a, 'two\nlines').encode()])), 'files, a line break in a name')
shutil.rmtree(W)
r = random.Random(SEED); T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True)
for k, kinds in enumerate((3, 5_000, 10**9)):
    f = T/str(k); f.write_text(''.join(f'{r.choice(["", "same start "])}{r.randrange(kinds)} {r.random()*r.choice([1, 1e6, -5]):.{r.randrange(9)}f}\n' if kinds > 9999 else f'line {r.randrange(kinds)}\n' for _ in range(150_000)))
    want = out('sh', '-c', f"sort {f} | uniq -c | sort -rn"); say(out(B+'tally', str(f)).split() == want.split(), 'tally', kinds); say(out(B+'tally', '-n', '7', str(f)).split() == b'\n'.join(want.split(b'\n')[:7]).split(), 'tally -n', kinds)
v = [r.uniform(-1e6, 1e6) for _ in range(200_000)]; f = T/'n'; f.write_text(''.join(f'x {a!r}\n' for a in v)); g = {l.split()[0]: float(l.split()[1]) for l in out(B+'nums', '-c', '2', str(f)).decode().splitlines()}
say(g['count'] == len(v) and all(abs(g[k]-w) < 2e-6 for k, w in (('sum', math.fsum(v)), ('min', min(v)), ('max', max(v)), ('median', statistics.median(v)), ('mean', statistics.fmean(v)))), 'nums', g)
print(f'{n} comparisons, {bad} different'); sys.exit(bool(bad))
