#!/usr/bin/env python3
"""Calls of `core`'s other commands beside the macOS tools: output, status and the files left behind have to be equal.

core_more_check.py [CALLS] [SEED]. PART=0/4 to PART=3/4 share one run among four processes. Everything happens in a temporary folder. Where core refuses on purpose, it has to
fail and leave every file as it was; the system's tool isn't run then. On Linux only what both systems share is compared.
"""
import os, random, shutil, stat, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CORE = str(Path(os.environ.get('CORE') or Path(__file__).resolve().parent.parent/'bin/core').resolve())  # the calls run in other folders
N = int(sys.argv[1]) if len(sys.argv) > 1 else 700
r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
MAC = sys.platform == 'darwin'
PART, PARTS_IN_ALL = map(int, os.environ.get('PART', '0/1').split('/'))
T = Path(tempfile.mkdtemp(prefix='core-more-')).resolve()
ENV = {'PATH': os.environ['PATH'], 'LC_ALL': 'C', 'TZ': 'America/Sao_Paulo', 'HOME': str(T/'home'), 'TMPDIR': str(T/'tmp')}
(T/'home').mkdir(); (T/'tmp').mkdir()
bad, count = [], {}


def tree(d):
    """What a folder holds: kind, permissions, contents, link text, and times where they were set on purpose."""
    out = {}
    for p in sorted(d.rglob('*')):
        s = p.lstat(); kind = stat.S_IFMT(s.st_mode)
        body = os.readlink(p) if stat.S_ISLNK(s.st_mode) else p.read_bytes() if stat.S_ISREG(s.st_mode) and s.st_mode & 0o400 else None
        old = int(s.st_mtime) if s.st_mtime < 1.6e9 else 'now'
        out[str(p.relative_to(d))] = (kind, s.st_mode & 0o7777 if not stat.S_ISLNK(s.st_mode) else 0, body, old, s.st_nlink if stat.S_ISREG(s.st_mode) else 0)
    return out


def scene(d):
    """The files that the tools which change something get to work on."""
    d.mkdir()
    for name, text in [('a', 'one\n'), ('b', 'two\n'), ('empty', ''), ('sp ace', 'x'), ('big', 'z' * 300_000)]: (d/name).write_text(text)
    for f in ['d/x', 'd/sub/y', 'd/sub/deep/z', 'full/a', 'e/.hidden']: (d/f).parent.mkdir(parents=True, exist_ok=True); (d/f).write_text(f)
    (d/'none').mkdir(); (d/'l').symlink_to('a'); (d/'ld').symlink_to('d'); (d/'dead').symlink_to('nowhere'); (d/'d/up').symlink_to('../b')
    os.link(d/'b', d/'hard'); os.chmod(d/'a', 0o755); os.chmod(d/'sp ace', 0o600); os.chmod(d/'d/sub', 0o750)
    for f in ['a', 'd/x', 'd/sub']: os.utime(d/f, (1_000_000_000, 1_100_000_000))
    return d


def go(cmd, data, cwd, env=ENV): return subprocess.run(cmd, input=data, capture_output=True, cwd=cwd, env=env, timeout=30)


def note(tool, ok, *what):
    n = count.setdefault(tool, [0, 0]); n[0] += 1; n[1] += not ok
    if not ok: bad.append((tool, *what))


def same(a, b=None, data=b'', files=False, out=True, exact=False, env=ENV):
    """Runs `core a` and `b`, each in its own copy of the scene."""
    global nr
    b = b or a; nr += 1; i = nr
    def job():
        if files: x, y = scene(T/f'{i}x'), scene(T/f'{i}y')
        else: x = y = T
        p, q = go([CORE, *a], data, x, env), go(b, data, y, env)
        fine = (not out or p.stdout.replace(bytes(x), b'@') == q.stdout.replace(bytes(y), b'@')) and (p.returncode == q.returncode if exact else (p.returncode == 0) == (q.returncode == 0))
        left = [k for k in [tree(x), tree(y)]] if files else [0, 0]
        diff = {k: (left[0].get(k), left[1].get(k)) for k in set(left[0]) | set(left[1]) if left[0].get(k) != left[1].get(k)} if files else {}
        return a, b, fine and not diff, p, q, diff
    jobs.append(job)


def refused(a, files=True, env=None):
    """core has to fail, and leave everything as it was."""
    global nr
    nr += 1; i = nr
    def job():
        x = scene(T/f'{i}x'); before = tree(x)
        p = go([CORE, *[w.replace('@', str(x)) for w in a]], b'', x, {**ENV, **(env or {})})
        return a, ['refused'], p.returncode not in (0, 101) and tree(x) == before and p.stderr != b'', p, p, {}
    jobs.append(job)


def end():
    """Cleans up, says what was found, and leaves."""
    for d in [T, *(p for p in T.rglob('*') if p.is_dir() and not p.is_symlink())]: os.chmod(d, 0o700)
    shutil.rmtree(T)
    total = sum(n for n, _ in count.values())
    print(f'{total} checks, {len(bad)} different', count)
    only = os.environ.get('ONLY')
    for b in [b for b in bad if not only or b[0] == only][:int(os.environ.get('SHOW', 12))]:
        if len(b) == 6 and hasattr(b[3], 'stdout'): print('\n', b[1], b[2] if b[2] != b[1] else '', '\n  core  ', b[3].returncode, b[3].stdout[:160], b[3].stderr[:160], '\n  usual ', b[4].returncode, b[4].stdout[:160], b[4].stderr[:160], '\n  files ', str(b[5])[:500])
        else: print('\n', str(b)[:900])
    sys.exit(bool(bad))


nr, jobs = 0, []


def text(n=None): return ''.join(r.choice(['a', 'b', 'B', 'z', 'Q', ' ', '  ', '\n', '\n\n', '\t', '0', '7', '-', '[', ']', 'é', '\\', 'hello', 'aab', '.']) for _ in range(n or r.choice([0, 1, 5, 60, 5000, 60000]))).encode()


# Random: tr, nl, base64, sums.
SETS = ['a', 'ab', 'a-z', 'A-Z', 'a-c', 'a-zA-Z', '0-9', '[:lower:]', '[:upper:]', '[:digit:]', '[:space:]', '[:punct:]', '[:alnum:]', '\\n', '\\t ', '\\141b', '[a]', '-a', 'a-', 'c-a', 'aa', 'hlo', '\\\\', '[:blank:]x', '[=a=]b', 'a-e0-3x-z']
TO = ['x', 'xy', 'A-Z', 'a-z', 'N-ZA-M', '\\n', ' ', '[x*]', '[x*2]y', 'xy[z*]', '_', '0-9', '\\0', 'z-a']
if not MAC:  # GNU's tr refuses these, or reads them in its own way.
    SETS = [x for x in SETS if x not in ('c-a', '[=a=]b', '[a]', 'a-')]; TO = [x for x in TO if x != 'z-a']
for _ in range(N):
    k = r.randrange(10); d = text()
    if k < 5:
        c = r.choice(['', '', '', '-c', '-C'])
        o, s = r.choice([('', 2), ('', 2), ('-d', 1), ('-s', 1), ('-s', 2), ('-ds', 2)])
        sets = [r.choice(SETS), r.choice(TO if o != '-ds' else SETS)][:s]
        if r.random() < .15 and s == 2 and o != '-ds' and not c: sets = r.choice([['[:lower:]', '[:upper:]'], ['[:upper:]', '[:lower:]']])
        if not MAC:  # GNU's -C is its -c, and one class has to become one byte.
            c = c and '-c'
            if s == 2 and (c or o == '-s') and o != '-ds': sets[1] = 'x'
        same(['tr', *([c] if c else []), *([o] if o else []), '--', *sets], data=d)
    elif k < 7 and not MAC:  # GNU's nl puts blanks for the text after a missing number, and closes the last line.
        o = [x for f, v in [('-w', ['1', '3', '9']), ('-s', ['', ': ']), ('-n', ['ln', 'rn', 'rz']), ('-v', ['0', '98']), ('-i', ['1', '7'])] if r.random() < .3 for x in (f, r.choice(v))]
        same(['nl', '-ba', *o], data=b''.join(r.choice([b'\n', b'a\n', b' \n', b'line two\n']) for _ in range(r.choice([0, 3, 40, 9000]))))
    elif k < 7:
        o = [x for f, v in [('-b', 'atn'), ('-h', 'atn'), ('-f', 'atn')] if r.random() < .4 for x in (f, r.choice(v))]
        for f, v in [('-w', ['1', '3', '9']), ('-s', ['', ': ', '\t\t']), ('-n', ['ln', 'rn', 'rz']), ('-v', ['0', '98', '1234567']), ('-i', ['1', '7'])]: o += [f, r.choice(v)] if r.random() < .3 else []
        o += ['-p'] if r.random() < .2 else []
        same(['nl', *o], data=b''.join(r.choice([b'\\:\\:\\:\n', b'\\:\\:\n', b'\\:\n', b'\n', b'a\n', b' \n', b'line two\n']) for _ in range(r.choice([0, 3, 40, 9000]))) + r.choice([b'', b'end']))
    elif k < 9:
        raw = r.randbytes(r.choice([0, 1, 2, 3, 57, 1000, 65535, 65536, 65537, 200_000]))
        if MAC: same(['base64', *r.choice([[], ['-b', '76'], ['-b', '5'], ['-b', '4']])], data=raw)
        elif raw: w = r.choice(['76', '5', '4']); same(['base64', '-b', w], ['base64', '-w', w], data=raw)
        same(['base64', '-d'], data=go(['base64', *r.choice([[], ['-b', '76'], ['-b', '7']])] if MAC else ['base64'], raw, T).stdout)
    else:
        f = T/f's{nr}'; f.write_bytes(r.randbytes(r.choice([0, 1, 55, 64, 111, 128, 5000, 262_144, 262_145, 1_500_000])))
        for t, a in [('sha1', '1'), ('sha384', '384'), ('sha512', '512')]: same([t, str(f), str(f)], ['shasum', '-a', a, str(f), str(f)])
        same(['sha1'], ['shasum'], data=d)
        if MAC: same(['md5', *r.choice([[], ['-q'], ['-r']]), str(f)]); same(['md5'], data=d)

# core does these the way of macOS, with other words or another answer than GNU's tools.
WAYS = {'mkdir -v n', 'mkdir -pv n//m/', 'ln -sfh none ld', 'ln l n', 'ln -sv a n', 'readlink -f dead', 'readlink -f missing', 'realpath missing', 'realpath -q missing', 'realpath', 'realpath l ld dead',
        'chmod -R 500 ld', 'cp -r d n', 'cp -R d/ e', 'cp -n a b', 'cp -v a n', 'mv a a', 'mv -v a n', 'rm -v a'}
# Fixed: what everybody types, and the corners.
if MAC: same(['md5', '-s', 'abc']); same(['md5', 'missing'])
same(['sha1', 'missing'], ['shasum', 'missing']); same(['sha1', '.'], ['shasum', '.'])
for a in ['mkdir n', 'mkdir n/m', 'mkdir -p n/m/o', 'mkdir -p d/sub', 'mkdir -p a', 'mkdir -p a/b', 'mkdir a', 'mkdir -m 700 n', 'mkdir -m u=rwx,go= n', 'mkdir -p -m 711 n/m', 'mkdir -v n', 'mkdir -pv n//m/', 'mkdir n1 a n2', 'mkdir ld', 'mkdir -p ld/n', 'mkdir dead',
          'touch n', 'touch a', 'touch -c n', 'touch -t 202001020304.05 a n', 'touch -t 0102030405 a', 'touch -t 9912312359 a', 'touch -r d/x b', 'touch -m -t 201001010000 b', 'touch -a a', 'touch missing/x', 'touch l', 'touch -h -t 201001010000 l', 'touch dead',
          'ln a n', 'ln a b', 'ln -f a b', 'ln -f a a', 'ln -s a n', 'ln -s a b', 'ln -sf a b', 'ln -s a d', 'ln -s ../a ../b d', 'ln -sf a ld', 'ln -sfn a ld', 'ln -sfh none ld', 'ln -s x dead', 'ln -sf x dead', 'ln missing n', 'ln d n', 'ln l n', 'ln -s d/x', 'ln d/x', 'ln -sv a n', 'ln a d', 'ln -f b hard', 'ln a b n',
          'readlink l', 'readlink a', 'readlink -n l', 'readlink l ld a', 'readlink -f l', 'readlink -f ld/x', 'readlink -f dead', 'readlink -f missing', 'readlink -f .', 'readlink -f d/../a', 'readlink -f ld/sub/..',
          'realpath l', 'realpath d/sub/../x', 'realpath missing', 'realpath -q missing', 'realpath', 'realpath l ld dead', 'realpath /',
          'chmod 644 a', 'chmod 0600 a b', 'chmod u+x b', 'chmod +x b', 'chmod go-rx a', 'chmod a=r a', 'chmod u=rw,g=u,o= a', 'chmod -x a', 'chmod -w a', 'chmod -R 700 d', 'chmod -R go-rwx d', 'chmod -R a+X d', 'chmod -R u+w,o-r d e', 'chmod 600 l', 'chmod 700 ld', 'chmod 755 missing', 'chmod 644 missing a', 'chmod +t none', 'chmod g+s none', 'chmod u+w- a', 'chmod 1755 none', 'chmod g=o a', 'chmod -R 500 ld',
          'cp a n', 'cp a b', 'cp b a', 'cp a d', 'cp a b empty d', 'cp a a', 'cp a l', 'cp l n', 'cp l b', 'cp -P l n', 'cp d n', 'cp -R d n', 'cp -r d n', 'cp -R d e', 'cp -R d/ n', 'cp -R d/ e', 'cp -R d/. e', 'cp -R d full', 'cp -p a n', 'cp -p a b', 'cp -Rp d n', 'cp -a d n', 'cp -a d e l none', 'cp -n a b', 'cp -n a n', 'cp -nR d e', 'cp -f a b', 'cp -v a n', 'cp a hard', 'cp big b', 'cp empty a', 'cp big n', 'cp missing n', 'cp a missing/n', 'cp a b missing', 'cp a missing b d', 'cp a ld', 'cp -R ld n', 'cp -RL ld n', 'cp -R l n', 'cp -RP ld n', 'cp dead n', 'cp -R dead n', 'cp d/x .', 'cp d a', 'cp -R d a', 'cp /dev/null n', 'cp a /dev/null', 'cp /dev/null a',
          'mv a n', 'mv a b', 'mv a d', 'mv a b d', 'mv d e', 'mv d n', 'mv d none', 'mv d a', 'mv a a', 'mv missing n', 'mv a missing/n', 'mv -n a b', 'mv -n a n', 'mv -f a b', 'mv -v a n', 'mv l n', 'mv ld n', 'mv a ld', 'mv a missing b d', 'mv dead n', 'mv d d/sub', 'mv a b missing', 'mv a l', 'mv full none', 'mv d/ n',
          'rm a', 'rm a b', 'rm missing', 'rm -f missing', 'rm -f', 'rm', 'rm d', 'rm -d none', 'rm -d d', 'rm -r d', 'rm -rf d e', 'rm -R none', 'rm l', 'rm -r ld', 'rm -rf dead', 'rm a missing b', 'rm -v a', 'rm -f a missing', 'rm -rf missing d', 'rm -r a', 'rm d/x d/up', 'rm -r d/sub', 'rm -- a',
          'tee n', 'tee a b', 'tee -a a n', 'tee missing/x n', 'tee', 'tee -i n']:
    if not MAC and a in WAYS: continue
    w = a.split(' ')
    # Folders that were removed or copied with -v come in the order the disk has them.
    same(w, files=True, data=b'some\ninput' if w[0] == 'tee' else b'')
same(['rm', 'sp ace'], files=True); same(['cp', 'sp ace', 'n n'], files=True); same(['cp', '-R', 'none', 'n\nm'], files=True)

# date: fixed times, so that both see the same.
for t in ['0', '1700000000', '1709164800', '951782400', '-86400', '4102444800', '1540695599', '1541300400']:
    for f in ['+%Y-%m-%d %H:%M:%S', '+%s', '+%a %A %b %B %d %e %j %U %W %V %G %u %w %y %C', '+%D %T %R %F %r %p %I %l %k %h %n%t%%', '+%Z %z', '+%c|%x|%X', '', '+', '+%', '+é %d', '+%v']:
        if not MAC and ('%v' in f or f == ''): continue
        base = ['date', '-r', t] if MAC else ['date', '-d', '@' + t]
        for u in ([], ['-u']): same(['date', *u, '-r', t, *([f] if f else [])], [base[0], *u, *base[1:], *([f] if f else [])])
if MAC:
    for v in ['-1d', '+1m', '-1m', '+1y', '-3w', '+36H', '-90M', '+5S', '+13m', '-14m', '+400d']:
        for t in ['1706716800', '1709208000', '1540695599', '1700000000']: same(['date', '-r', t, '-v' + v, '+%F %T %Z']); same(['date', '-r', t, '-v', v, '-v+1d', '+%F %T %z'])
    for f, t in [('%Y-%m-%d %H:%M:%S', '2024-02-29 12:34:56'), ('%Y%m%d%H%M%S', '20200101000000'), ('%d/%m/%Y %H:%M:%S', '31/12/1999 23:59:59'), ('%s', '1700000000'), ('%s', '1541309400'), ('%s', '1541313000'), ('%s%%', '1541309400%'), ('%s%%', '1541313000%'), ('%%%Y-%m-%d %H:%M:%S', '%2024-02-29 12:34:56'), ('%Y-%m-%d', 'nonsense')]: same(['date', '-j', '-f', f, t, '+%s %F %T'])
    for o in ['-I', '-R', '-Idate', '-Iseconds', '-Iminutes', '-Ihours']: same(['date', '-r', '1700000000', o])
    same(['date', '-r', 'a', '+%F'], files=True)

# Tools that start others.
E = ['env', '-i', 'A=1', 'B=2']
for a in [['env', '-i'], E, [*E, 'A=3'], [*E, 'sh', '-c', 'echo $A$B; exit 7'], ['env', '-i', 'PATH=/bin:/usr/bin', 'X=a=b', 'env'], ['env', '-u', 'HOME'], ['env', '-u', 'HOME', '-u', 'NOPE', 'Z=ü'], ['env', 'missing-command'], ['env', '/'], ['env'], ['env', 'HOME=/x'], ['env', '-', 'Q=1'], ['env', 'sh', '-c', 'kill -9 $$'],
          ['nice', 'nice'], ['nice', 'sh', '-c', 'exit 3'], ['nice', '-n', '3', 'sh', '-c', 'ps -o nice= -p $$'], ['nice', '-n', '99', 'sh', '-c', 'ps -o nice= -p $$'], ['nice', 'sh', '-c', 'ps -o nice= -p $$'], ['nice', 'missing-command'], ['nice'], ['nice', '-n', 'x', 'true'],
          ['timeout', '5', 'sh', '-c', 'exit 9'], ['timeout', '0.2', 'sleep', '5'], ['timeout', '-s', 'KILL', '0.2', 'sleep', '5'], ['timeout', '-s', 'INT', '0.2', 'sleep', '5'], ['timeout', '-k', '0.2', '0.2', 'sh', '-c', 'trap "" TERM; while :; do sleep 0.05; done'], ['timeout', '-p', '0.2', 'sleep', '5'], ['timeout', '--preserve-status', '0.2', 'sleep', '5'],
          ['timeout', '-f', '0.2', 'sleep', '5'], ['timeout', '0', 'true'], ['timeout', '5', 'missing-command'], ['timeout', '5', '/'], ['timeout', '1m', 'cat'], ['timeout', '0.3', 'sh', '-c', 'trap "echo got; exit 4" TERM; while :; do sleep 0.02; done'], ['timeout', '-p', '0.3', 'sh', '-c', 'trap "exit 4" TERM; while :; do sleep 0.02; done'],
          ['timeout', 'x', 'true'], ['timeout', '5'], ['true'], ['false'], ['true', 'x', '--y'], ['sleep', '0.01'], ['sleep', '0.01s'], ['sleep', '0.0001m'], ['sleep', 'x'], ['sleep']]:
    if not MAC and a in (['nice'], ['timeout', '-p', '0.2', 'sleep', '5'], ['timeout', '--preserve-status', '0.2', 'sleep', '5']): continue  # GNU's nice alone prints the level, and its timeout says 143 where core ends by the signal.
    b = ['/usr/bin/' + a[0] if (Path('/usr/bin')/a[0]).exists() else a[0], *a[1:]]
    same(a, b, data=b'in', exact=a[0] == 'timeout' and a[1:] not in (['x', 'true'], ['5']))

# What core refuses on purpose. `rm` on these is never tried with the system's tool.
for a in [['rm', '-rf', '.'], ['rm', '-rf', '..'], ['rm', '-rf', 'd/..'], ['rm', '-rf', 'd/.'], ['rm', '-rf', './'], ['rm', '-rf', ''], ['rm', '-f', 'a', ''], ['rm', 'a', '.'], ['rm', '/'], ['rm', '//'], ['rm', '-r', 'ld/'], ['rm', '-rf', 'ld/'], ['rm', '-i', 'a'], ['rm', '-P', 'a'], ['rm', '-rfx', 'd'],
          ['cp', '-R', 'd', 'd/sub/n'], ['cp', '-R', 'd', 'd'], ['cp', '-R', 'd', 'ld'], ['cp', '-i', 'a', 'b'], ['cp', 'a'], ['cp', '', 'n'], ['cp', 'a', 'dead'], ['mv', '-i', 'a', 'b'], ['mv', 'a'], ['chmod', '999', 'a'], ['chmod', 'z+x', 'a'], ['chmod', '-v', '600', 'a'], ['mkdir'], ['mkdir', ''], ['touch'], ['touch', '-t', '13', 'a'], ['touch', '-A', '01', 'a'],
          ['ln'], ['ln', '-F', 'a', 'b'], ['ln', '-sf', 'a', 'a'], ['ln', '-sf', 'x', 'd/x'], ['ln', '-sf', '@/a', 'a'], ['ln', '-f', 'a', './a'], ['ln', '-sf', '../ld/x', 'd/x'], ['mktemp', 'abc'], ['mktemp', 'aXXXb'], ['tr', 'a'], ['tr', 'a', ''], ['tr', '-u'], ['tr', '-x', 'a', 'b'], ['nl', '-b', 'pa', 'a'], ['nl', '-l', '2', 'a'], ['base64', 'a'], ['base64', '-d', '-i', 'a'], ['base64', '-w', '0'], ['md5', '-x'], ['sha1', '-c', 'a'], ['date', '1200'], ['date', '-s', 'now'], ['date', '+%Q'], ['date', '+%-d'], ['date', '-v1d'], ['env', '-S', 'a b'], ['timeout', '-v', '1', 'true'], ['timeout', '-s', 'NOPE', '1', 'true'], ['tee', '-p', 'n']]: refused(a)
if MAC:
    same(['mkdir', '-p', '-m', '700', 'fresh/..'], files=True); same(['mkdir', '-p', '-m', '700', 'fresh/n/'], files=True)
    for m in ['-w', '-rw', '+w', 'a-w', '=rx', 'u+x,g-w']: same(['mkdir', '-m', m, 'fresh'], files=True)
for home in ['d', 'd/', 'd/sub', 'ld', 'd/sub/deep']: refused(['rm', '-rf', 'a', 'd'], env={'HOME': home})

# realpath -s and -m, which macOS doesn't have: against Python, which knows both ways.
P = scene(T/'paths'); (P/'d/sub/round').symlink_to('round'); (P/'far').symlink_to('nowhere/at/all'); (P/'out').symlink_to('/tmp')
def paths(o, want, q):
    """`want` is the path that has to come, or nothing where core has to fail."""
    jobs.append(lambda: (['realpath', *o, q], [want], (p := go([CORE, 'realpath', *o, q], b'', P)).stdout.decode() == (want + '\n' if want else '') and (p.returncode == 0) == bool(want), p, p, {}))
here = os.getcwd(); os.chdir(P)
PARTS = ['a', 'd', 'sub', 'x', 'ld', 'l', 'far', 'out', '.', '..', '', 'missing', 'sp ace', 'none', 'dead']
for _ in range(N):
    q = r.choice(['', '', '/', str(P) + '/']) + '/'.join(r.choice(PARTS) for _ in range(r.randrange(1, 7))) or '.'
    flat = '/' + os.path.abspath(q).lstrip('/')
    paths([r.choice(['-ms', '-sm'])], flat, q); paths(['-m'], os.path.realpath(q), q)
    paths(['-s'], flat if os.path.lexists(q) and os.path.lexists(flat) else '', q)
os.chdir(here)
for o, q in [('-m', 'd/sub/round'), ('-m', ''), ('-ms', ''), ('-s', ''), ('-s', 'missing')]: note('realpath', (p := go([CORE, 'realpath', o, q], b'', P)).returncode == 1 and p.stderr, o, q, p); note('realpath', (p := go([CORE, 'realpath', '-q', o, q], b'', P)).returncode == 1 and not p.stdout + p.stderr, '-q', o, q, p)

# which: PATH as people set it, and as they don't.
W = scene(T/'which'); (W/'bin').mkdir()
for f, m in [('bin/tool', 0o755), ('bin/shut', 0o644), ('d/tool', 0o755), ('tool', 0o711)]: (W/f).write_text('#!/bin/sh\n'); os.chmod(W/f, m)
(W/'bin/dir').mkdir(); (W/'bin/lost').symlink_to('nowhere'); (W/'bin/link').symlink_to('tool')
WHICH = '/usr/bin/which'
def beside(a, cwd, env=ENV, data=b'', b=None, err=False):
    """One call in a folder that nothing changes."""
    b = b or [next((x for x in ('/usr/bin/' + a[0], '/bin/' + a[0]) if os.path.exists(x)), a[0]), *a[1:]]
    jobs.append(lambda: (a, b, (p := go([CORE, *a], data, cwd, env)).stdout == (q := go(b, data, cwd, env)).stdout and p.returncode == q.returncode and (not err or bool(p.stderr) == bool(q.stderr)), p, q, {}))
if MAC or os.path.exists(WHICH):
    for path in ['bin:d', 'd:bin', 'bin:bin/', ':bin', 'bin:', 'bin::d', '/usr/bin:/bin', str(W/'bin'), 'missing:bin', 'bin/tool', '/', '']:
        for a in [['tool'], ['-a', 'tool'], ['tool', 'nope', 'link'], ['shut'], ['dir'], ['lost'], ['sh', 'ls'], ['-a', 'sh', 'tool'], ['./tool'], ['bin/tool'], ['bin/shut'], ['bin'], ['/bin/sh'], ['-s', 'tool'], ['-s', 'nope'], ['--', 'tool'], ['']]:
            if MAC or '-s' not in a and '' not in a and path: beside(['which', *a], W, {**ENV, 'PATH': path})
    if MAC: beside(['which', 'ls'], W, {k: v for k, v in ENV.items() if k != 'PATH'})

# cmp: equal, different early and late, one longer than the other.
K = T/'cmp'; K.mkdir()
for i in range(max(N // 8, 20)):
    n = r.choice([0, 1, 7, 8, 9, 100, 5000, 262_143, 262_144, 262_145, 600_000]); x = bytearray(r.choice(b'ab\n\0\xff') for _ in range(min(n, 5000))) * (n // 5000 + 1); x = x[:n]; y = bytearray(x)
    for _ in range(r.choice([0, 1, 1, 2, 9])):
        if y: y[r.randrange(len(y))] = r.randrange(256)
    k = r.randrange(5)
    if k == 0: y += b'more'
    elif k == 1: y = y[:r.randrange(len(y) + 1)]
    (K/f'{i}a').write_bytes(x); (K/f'{i}b').write_bytes(y); o = r.choice([[], [], ['-l'], ['-s']])
    a = ['cmp', *o, *r.choice([[f'{i}a', f'{i}b'], [f'{i}b', f'{i}a']])]
    if MAC: beside(a, K, err=True); beside(['cmp', *o, '-', f'{i}b'], K, data=bytes(x), err=True)
    else: note('cmp', go([CORE, 'cmp', '-s', *a[-2:]], b'', K).returncode == go(['cmp', '-s', *a[-2:]], b'', K).returncode, a)  # GNU's says "byte" for "char".
for a in [['0a', 'missing'], ['missing', '0a'], ['-s', '0a', 'missing'], ['0a', '.'], ['0a', '0a'], ['/dev/null', '/dev/null'], *([['-', '-'], ['0a']] if MAC else []), ['-s', '-l', '0a', '0b']]: beside(['cmp', *a], K, err=True)

# cksum: sizes around the pieces it is cut into.
for n in [0, 1, 3, 7, 8, 9, 15, 16, 17, 255, 256, 4096, 65_535, 65_537, 262_143, 262_144, 262_145, 1_000_003, 9_000_001]:
    (K/f'sum{n}').write_bytes(r.randbytes(n)); beside(['cksum', f'sum{n}'], K); beside(['cksum'], K, data=(K/f'sum{n}').read_bytes()[:200_000])
beside(['cksum', 'sum0', 'missing', 'sum9'], K); beside(['cksum', '.'], K)

# od: every type and place. GNU's lines look different.
if MAC:
    D = T/'od'; D.mkdir(); (D/'all').write_bytes(bytes(range(256))); (D/'zero').write_bytes(b'\0' * 100); (D/'even').write_bytes(b'\0' * 96); (D/'three').write_bytes(b'xyz'); (D/'none').write_bytes(b''); (D/'text').write_bytes(text(3000))
    (D/'rows').write_bytes(b''.join(r.choice([b'a' * 16, b'b' * 16, bytes(16)]) for _ in range(9000)) + b'a' * 5)
    for _ in range(N):
        o = [x for f, v in [('-A', 'doxn'), ('-j', ['1', '3', '16', '0x20', '020', '99', '100']), ('-N', ['1', '15', '16', '17', '48', '64', '70'])] if r.random() < .4 for w in [r.choice(v)] for x in r.choice([(f, w), (f + w,)])]
        o += r.choice([[], ['-v']]) + r.choice([[], ['-b'], ['-c'], ['-x'], ['-o'], *[['-t', t] for t in ['x1', 'x2', 'x4', 'o1', 'o2', 'o4', 'c', 'a', 'x', 'o']], ['-tx1'], ['-An', '-tx1']])
        w = r.choice([['all'], ['zero'], ['even'], ['three'], ['none'], ['text'], ['rows'], ['three', 'zero'], ['three', 'missing', 'all']])
        past = [int(x, 0) if x != '020' else 16 for f, x in zip(o, o[1:]) if f == '-j'] + [int(x[2:], 0) if x != '-j020' else 16 for x in o if x.startswith('-j') and x != '-j']
        if past and past[0] > sum((D/x).stat().st_size for x in w if x != 'missing'): continue  # macOS doesn't always notice; core does, see below.
        beside(['od', *o, *w], D)
    for t in ['x1', 'c', 'a', 'o2']: beside(['od', '-t', t], D, data=text())
else:
    for _ in range(N // 4):
        d = r.randbytes(r.randrange(1, 300)); n = r.choice(['1', '2', '4']); p, q = go([CORE, 'od', '-An', '-v', '-tx' + n], d, T), go(['od', '-An', '-v', '-tx' + n], d, T); note('od', p.stdout.split() == q.stdout.split(), n, d)
p = subprocess.run([CORE, 'od', '-N', '4', '-An', '-tx1', '/dev/zero'], capture_output=True, timeout=20); note('od', p.stdout.split() == [b'00'] * 4, 'an endless file', p)

# ls. Sums, columns and signs are those of macOS, so on Linux only names and their order are compared.
L = scene(T/'ls'); (L/'d/.q').touch(); (L/'B').touch(); (L/'é').touch(); (L/'new\nline').touch(); os.mkfifo(L/'pipe'); (L/'none/deep/er').mkdir(parents=True); os.chmod(L/'big', 0o6755); os.chmod(L/'none', 0o1777); os.chmod(L/'empty', 0o7000)
for i, f in enumerate(['b', 'B', 'big', 'sp ace', 'full', 'e']): os.utime(L/f, (0, [1_200_000_000, 1_200_000_000, 1_700_000_000, time.time() - 183 * 86_400, time.time() + 90_000, time.time() - 181 * 86_400][i]))
for n in [999, 1000, 1023, 1024, 10_188, 10_189, 99_999, 1_022_976, 1_048_575, 10_480_000]: f = L/'full'/f'n{n}'; f.touch(); os.truncate(f, n)
if MAC: subprocess.run(['chmod', '+a', 'everyone allow read', 'a'], cwd=L)
WHERE = [[], [], ['.'], ['d'], ['d/'], ['d', 'a', 'e'], ['b', 'a'], ['ld'], ['ld/'], ['l'], ['dead'], ['full'], ['none', 'missing', 'a'], ['missing'], ['pipe', 'big', 'd/sub'], ['none/deep/er'], ['full', 'e'], ['--', 'a']]
for _ in range(N):
    o = [x for x in 'aAFRrtSd1' + ('lh' if MAC else '') if r.random() < (.3 if x not in 'd1' else .1)]; r.shuffle(o); w = r.choice(WHERE)
    if not MAC and '1' not in o: o.append('1')
    if 'missing' in w and {'t', 'S', 'r'} & {*o}: continue  # a missing name confuses the order of macOS
    if 'R' in o: w = [x.rstrip('/') for x in w]  # macOS would say d//sub
    if not MAC and ('F' in o or 'missing' in w or ('R' in o and len(w) <= 1) or ('a' in o and 'A' in o)): continue  # GNU's -F follows links, status is 2, -R prints a top header for one dir, and -a/-A last wins.
    beside(['ls', *r.choice([['-' + x for x in o], ['-' + ''.join(o)] if o else []]), *w], L)
if MAC:
    for a in [['-l', '/etc/hosts', '/dev/null', '/bin/ls'], ['-lh', '/etc/hosts', '/dev/null'], ['-l', '/usr/bin'], ['-la', '/'], ['-lh', '/usr/lib'], ['-ld', '/private/tmp', '/usr/bin/sudo'], ['-lR', '/usr/share/man/man7'], ['-RF', '/usr/share/zoneinfo']]: beside(['ls', *a], L)
    if os.geteuid(): (L/'shut').mkdir(mode=0); beside(['ls', 'shut'], L); beside(['ls', '-lR'], L); beside(['ls', '-R', 'shut', 'a'], L)

# stat: each field with each way to print it. GNU's -c is compared where that tool is.
if MAC:
    for f in [L/'a', L/'l', L/'d', L/'big', L/'empty', '/dev/disk0', L/'none']:
        f = str(f); beside(['stat', f], L); beside(['stat', '-L', f], L)
        if not f.endswith(('big', 'empty', 'none')): beside(['stat', '-x', f], L)  # macOS writes 4755 as 44755 there
        for what in ['d', 'Hd', 'Ld', 'i', 'p', 'Hp', 'Mp', 'Lp', 'Sp', 'SHp', 'SMp', 'SLp', 'l', 'u', 'Su', 'g', 'Sg', 'r', 'Hr', 'Lr', 'a', 'm', 'c', 'B', 'Sa', 'Sm', 'Sc', 'SB', 'Fm', 'z', 'b', 'k', 'f', 'N', 'SN', 'Y', 'SY', 'T', 'HT', 'LT', 'Oz', 'Xz', 'Dz', 'Uz', 'Xm', 'Om', 'Op', 'Xp', 'Dp']:
            shapes = ['', '-20', '20', '020', '.3', '12.5', '#', '#20', '-', '0', '+', ' ', '+12', '-#14.9', '.0', '.12', '#.3']
            beside(['stat', '-f', '|'.join('%' + x + what for x in (shapes if what[0] not in 'SF' and what not in ('N', 'Y', 'T', 'HT', 'LT') else [x for x in shapes if '#' not in x and '0' != x[:1]])), f], L)
    for a in [['-n', 'a', 'b'], ['-f', '%Sm', '-t', '%Y-%m-%dT%H:%M', 'a', 'b'], ['-f', '%@ %N%n%t%%', 'a', 'b', 'missing', 'd'], ['-L', 'dead', 'l'], ['missing'], ['-Lf', '%N %HT', 'ld', 'dead'], ['-f', '', 'a'], ['-f', 'plain é', 'a']]: beside(['stat', *a], L)
GSTAT = shutil.which('gstat') or (None if MAC else 'stat')
if GSTAT:
    for f in ['a', 'l', 'd', 'big', 'empty', 'pipe', '/dev/null']:
        for o in ([], ['-L']): beside(['stat', *o, '-c', '%n|%s|%b|%B|%o|%a|%A|%f|%h|%i|%u|%g|%U|%G|%d|%D|%t|%T|%F|%X|%Y|%Z|%x|%y|%z|%%' + ('' if f == '/dev/null' else '|%w|%W'), f], L, b=[GSTAT, *o, '-c', '%n|%s|%b|%B|%o|%a|%A|%f|%h|%i|%u|%g|%U|%G|%d|%D|%t|%T|%F|%X|%Y|%Z|%x|%y|%z|%%' + ('' if f == '/dev/null' else '|%w|%W'), f])
for f in ['a', 'l', 'd', 'big', 'pipe', 'empty']:  # and Python knows most of it everywhere
    s = os.lstat(L/f); p = go([CORE, 'stat', '-c', '%n|%s|%b|%o|%a|%A|%f|%h|%i|%u|%g|%d|%D|%X|%Y|%Z|%y', f], b'', L)
    day = subprocess.run([sys.executable, '-c', f'import time; print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime({s.st_mtime_ns // 10**9})) + ".{s.st_mtime_ns % 10**9:09d}" + time.strftime(" %z", time.localtime({s.st_mtime_ns // 10**9})))'], env=ENV, capture_output=True, text=True).stdout.strip()
    note('stat', p.stdout.decode().rstrip('\n') == '|'.join(map(str, [f, s.st_size, s.st_blocks, s.st_blksize, '%o' % (s.st_mode & 0o7777), stat.filemode(s.st_mode), '%x' % s.st_mode, s.st_nlink, s.st_ino, s.st_uid, s.st_gid, s.st_dev, '%x' % s.st_dev, int(s.st_atime_ns // 10**9), s.st_mtime_ns // 10**9, s.st_ctime_ns // 10**9, day])), f, p, day)

# xargs: the same words, in the same batches, and the same end. GNU's has other numbers for failures, and runs a command without words.
X = scene(T/'xargs'); SHOW = ['sh', '-c', 'printf "%s:" "$#"; printf "<%s>" "$@"; echo', 'x']
for _ in range(N):
    d = ' '.join(r.choice(['a', 'b c', '"q  r"', "'s t'", '\\ ', '\\"x', '""', 'é', '-n', '\n', '\n\n', '\t', '  ', "it\\'s", '{}', 'x"y z"w']) for _ in range(r.choice([0, 1, 4, 30]))).encode() + r.choice([b'', b'\n', b' ', b' "open', b'\\'])
    if d.endswith(b'""'): d += b'\n'  # macOS loses an empty word at the very end
    k = r.randrange(4)
    if not MAC and (not d.strip() or d.endswith((b'open', b'\\'))): continue
    if k == 0: beside(['xargs', *r.choice([[], ['-r'], ['-n', '1'], ['-n3'], ['-rn2']]), *SHOW], X, data=d)
    elif k == 1: beside(['xargs', '-0', *r.choice([[], ['-n1'], ['-r', '-n', '2']]), *SHOW], X, data=b'\0'.join(r.choice([b'a', b'b  c', b'\n', b'"', b'\\', b"'x"]) for _ in range(r.choice([1, 3, 20]))) + r.choice([b'', b'\0']))
    elif k == 2: beside(['xargs', *r.choice([['-I{}'], ['-I', '%']]), *SHOW, r.choice(['{}', '-{}-', '%', '{}{}', 'no']), '{} %'], X, data=b'\n'.join(r.choice([b'a', b'b c', b'  lead', b'', b'"q r"', b'x\\ y']) for _ in range(r.choice([1, 5]))) + b'\n')
    else: beside(['xargs', *r.choice([[], ['-n1']]), *r.choice([['true'], ['false'], ['sh', '-c', 'exit 3'], ['sh', '-c', 'echo $0; exit 255'], ['sh', '-c', 'echo $0; kill -9 $$'], ['missing-command'], ['/'], ['sh', '-c', 'cat; echo $0'], []])], X, data=b'1 2 3') if MAC else None
if MAC: beside(['xargs', 'sh', '-c', 'echo $#'], X, data=' '.join(map(str, range(12_345))).encode())
beside(['xargs', '-n', '400', 'echo'], X, data=(b'w' * 90 + b' ') * 3000)
# What the new ones don't know, they refuse.
for a in [['realpath', '-e', 'a'], ['realpath', '--relative-to=.', 'a'], ['which'], ['which', '-x', 'ls'], ['cmp', 'a'], ['cmp', '-b', 'a', 'b'], ['cmp', '-n', '1', 'a', 'b'], ['cmp', 'a', 'b', '1'], ['cksum', '-o', '1', 'a'], ['cksum', '-a', 'sha256', 'a'], ['od', '-t', 'f4', 'a'], ['od', '-t', 'x1', '-c', 'a'], ['od', '-t', 'x1z', 'a'], ['od', '-A', 'q', 'a'], ['od', '-N', '0', 'a'], ['od', '-N', '070', 'a'], ['od', '-N', '1k', 'a'], ['od', '-j', '99', 'a'], ['od', '-w8', 'a'],
          ['stat'], ['stat', '-s', 'a'], ['stat', '-f', '%Q', 'a'], ['stat', '-f', '%', 'a'], ['stat', '-f', '%Sz', 'a'], ['stat', '-f', '%Sf', 'a'], ['stat', '-c', '%N', 'a'], ['stat', '-c', '%5s', 'a'], ['stat', '-c', '%', 'a'], ['stat', '-c', '%n', '-f', '%N', 'a'], ['stat', '-c', '%n', '-t', '%Y', 'a'], ['stat', '--printf', '%n', 'a'], ['ls', '-C'], ['ls', '-i'], ['ls', '-n'], ['ls', '--color'], ['ls', '-u'],
          ['xargs', '-L', '1', 'rm'], ['xargs', '-t', 'rm'], ['xargs', '-d', ',', 'rm'], ['xargs', '-n', '0', 'rm'], ['xargs', '-n', 'x', 'rm'], ['xargs', '-I', '', 'rm'], ['xargs', '-I{}', '-n1', 'rm', '{}'], ['xargs', '-I{}', '{}'], ['xargs', '-P', '-1', 'rm'], ['df', '-i'], ['df', '-T', 'apfs'], ['df', '--total']]: refused(a)

with ThreadPoolExecutor(6) as ex:
    for a, b, ok, p, q, diff in ex.map(lambda j: j(), jobs[PART::PARTS_IN_ALL]): note(a[0], ok, a, b, p, q, diff)

if PART: end()
# One at a time from here, and all in the first part.
for n in ['4', '0']: p = go([CORE, 'xargs', '-P', n, '-n1', 'sh', '-c', 'sleep 0.$0; echo $0'], b'4 3 2 1 ' * 3, X); note('xargs', sorted(p.stdout.split()) == sorted(b'4 3 2 1 '.split() * 3) and p.returncode == 0, '-P', n, p)
p = go([CORE, 'xargs', '-I{}', *SHOW, '{}'], b'a  b\n' + b'l' * 9000 + b'\n', X); note('xargs', p.stdout == b'1:<a  b>\n1:<' + b'l' * 9000 + b'>\n', '-I keeps blanks and long lines, unlike the one of macOS', p)
p = go([CORE, 'xargs', '-0', 'echo'], b'x' * 2_000_000, X); note('xargs', p.returncode == 1 and p.stdout == b'' and p.stderr, 'a word that is too long', p)
p = subprocess.run(['bash', '-c', 'trap "" CHLD; echo 1 | exec "$0" xargs false', CORE], timeout=20); note('xargs', p.returncode == 1, 'started with SIGCHLD ignored', p)

# df: free space moves while both look, so numbers may differ a little, but neither the columns nor the names.
def near(a, b):
    x, y = a.split(b'\n'), b.split(b'\n')
    def close(u, v):
        if u == v: return True
        i, j = (float(w.strip(b'%GMKTikm')) if w[:1].isdigit() else -1 for w in (u, v)); return min(i, j) >= 0 and (abs(i - j) <= max(i, j) * .02 or abs(i - j) <= 1)
    return len(x) == len(y) and all(len(p.split()) == len(q.split()) and all(map(close, p.split(), q.split())) and abs(len(p) - len(q)) <= 2 for p, q in zip(x, y))
if MAC:
    for a in [[], ['-h'], ['-k'], ['-P'], ['-Pk'], ['-hP'], ['-Ph'], ['-hk'], ['-kh'], ['/'], ['-h', '/', '/dev'], ['.', '/tmp'], ['-P', '/dev'], ['/dev'], ['missing', '/'], ['missing'], ['/dev/null'], ['-k', '/System/Volumes/VM']]:
        for _try in range(5):
            p, q = go([CORE, 'df', *a], b'', T), go(['/bin/df', *a], b'', T)
            if near(p.stdout, q.stdout): break
        note('df', near(p.stdout, q.stdout) and p.returncode == q.returncode, a, p, q)
    p, q = go([CORE, 'df', '-k', '/dev'], b'', T), go(['/bin/df', '-k', '/dev'], b'', T); note('df', p.stdout == q.stdout, 'a disk that holds still', p, q)
else:
    p, q = go([CORE, 'df', '-k', '/', '/dev'], b'', T), go(['df', '-k', '/', '/dev'], b'', T); f = lambda o: [(w[0], w[1], w[-1]) for w in (l.split() for l in o.decode().split('\n')[1:-1])]; note('df', f(p.stdout) == f(q.stdout), p, q)
    p = go([CORE, 'df'], b'', T); note('df', p.returncode == 0 and any(l.endswith(b' /') for l in p.stdout.split(b'\n')), p)

x = scene(T/'names')
odd = os.fsencode(x) + b'/\xff\xfe'
if not MAC: open(odd, 'w').close(); note('rm', go([CORE, 'rm', odd], b'', x).returncode == 0 and not os.path.exists(odd), 'a name that is no UTF-8')
for args, where, kind in [([], T/'tmp', 'f'), (['-d'], T/'tmp', 'd'), (['-t', 'pre'], T/'tmp', 'f'), (['-d', '-t', 'pre'], T/'tmp', 'd'), (['oneXXXXXX'], x, 'f'), (['-d', 'd/twoXXXX'], x, 'd'), (['-p', str(x/'none')], x/'none', 'f'), (['-u'], T/'tmp', None)]:
    p = go([CORE, 'mktemp', *args], b'', x); f = x/p.stdout.decode().rstrip('\n')
    note('mktemp', p.returncode == 0 and 'XXX' not in f.name and (f.is_dir() if kind == 'd' else f.is_file() if kind else not f.exists()) and where in f.parents and (not kind or f.lstat().st_mode & 0o777 == (0o700 if kind == 'd' else 0o600)), args, p)
note('mktemp', go([CORE, 'mktemp', 'missing/aXXXX'], b'', x).returncode != 0, 'in a missing folder')

# A link inside a tree never leads out of it.
(x/'safe').mkdir(); (x/'safe/keep').write_text('k'); (x/'t/in').mkdir(parents=True); (x/'t/in/out').symlink_to(x/'safe'); (x/'t/abs').symlink_to('/')
os.chmod(x/'safe/keep', 0o640)
go([CORE, 'chmod', '-R', '700', 't'], b'', x); note('chmod', (x/'safe/keep').stat().st_mode & 0o777 == 0o640, 'followed a link')
p = go([CORE, 'rm', '-rf', 't'], b'', x); note('rm', p.returncode == 0 and not (x/'t').exists() and (x/'safe/keep').read_text() == 'k', 'followed a link', p)

(x/'loop/in').mkdir(parents=True); (x/'loop/in/back').symlink_to('..'); (x/'loop/f').write_text('f')
p = go([CORE, 'cp', '-r', 'loop', 'loop2'], b'', x); note('cp', p.returncode == 1 and (x/'loop2/f').exists() and len(list((x/'loop2').rglob('*'))) == 2, 'a link back up', p)
(x/'behind').symlink_to('b')
p = go(['sh', '-c', 'umask 0300; exec "$0" mkdir -p -m 755 up/on', CORE], b'', x); note('mkdir', p.returncode == 0 and (x/'up/on').is_dir(), 'the mask closes the folder on the way', p)
p = go([CORE, 'ln', '-f', 'behind', 'b'], b'', x); note('ln', p.returncode == 0 and not list(x.glob('.core-*')), 'left a file behind', p)
# A deep and a wide tree; a folder that can't be emptied stays with a message.
deep = x/'deep'; deep.joinpath(*['n'] * 150).mkdir(parents=True); wide = x/'wide'; wide.mkdir(); [(wide/f'f{i}').touch() for i in range(5000)]
p = go([CORE, 'rm', '-r', 'deep', 'wide'], b'', x); note('rm', p.returncode == 0 and not deep.exists() and not wide.exists(), 'deep and wide', p)
if os.geteuid():
    (x/'shut/in').mkdir(parents=True); (x/'shut/in/f').touch(); os.chmod(x/'shut/in', 0o500); p = go([CORE, 'rm', '-rf', 'shut'], b'', x); note('rm', p.returncode == 1 and (x/'shut/in/f').exists(), 'shut', p); os.chmod(x/'shut/in', 0o700)
    os.chmod(x/'a', 0o444); before = (x/'a').read_bytes(); p = go([CORE, 'cp', 'b', 'a'], b'', x); note('cp', p.returncode != 0 and (x/'a').read_bytes() == before, 'over a file for reading only', p)
    p = go([CORE, 'cp', '-f', 'b', 'a'], b'', x); note('cp', p.returncode == 0 and (x/'a').read_bytes() == (x/'b').read_bytes(), '-f over a file for reading only', p)

# A copy is complete or absent: the target is only ever the old or the new contents, and nothing else stays behind.
old, new = b'o' * 3_000_000, b'n' * 40_000_000; (x/'from').write_bytes(new); (x/'to').write_bytes(old); seen = set()
p = subprocess.Popen([CORE, 'cp', 'from', 'to'], cwd=x)
while p.poll() is None: d = (x/'to').read_bytes(); seen.add('old' if d == old else 'new' if d == new else 'half')
note('cp', p.returncode == 0 and 'half' not in seen and (x/'to').read_bytes() == new and not list(x.glob('.core-*')), 'a half copy was seen', seen)

# Extended attributes go along on macOS.
if MAC:
    subprocess.run(['xattr', '-w', 'user.x', '1', 'b'], cwd=x); go([CORE, 'cp', 'b', 'attr'], b'', x)
    note('cp', b'user.x' in subprocess.run(['xattr', 'attr'], cwd=x, capture_output=True).stdout, 'lost an attribute')
    # Another disk: mv copies and then removes.
    img = T/'disk.dmg'
    if subprocess.run(['hdiutil', 'create', '-size', '10m', '-fs', 'APFS', '-volname', T.name, str(img)], capture_output=True).returncode == 0:
        vol = T/'vol'; vol.mkdir()
        if subprocess.run(['hdiutil', 'attach', str(img), '-mountpoint', str(vol), '-nobrowse'], capture_output=True).returncode == 0:
            try:
                y = scene(T/'disk'); was = tree(y/'d'); p = go([CORE, 'mv', 'd', str(vol)], b'', y); note('mv', p.returncode == 0 and not (y/'d').exists() and tree(vol/'d') == was, 'to another disk', p, was, tree(vol/'d') if (vol/'d').exists() else 0)
                p = go([CORE, 'mv', 'a', str(vol/'a')], b'', y); note('mv', p.returncode == 0 and not (y/'a').exists() and (vol/'a').read_text() == 'one\n', 'a file to another disk', p)
            finally: subprocess.run(['hdiutil', 'detach', str(vol)], capture_output=True)

# BLAKE3: fixed answers of its own test vectors (bytes counting up to 250), and large files against the one-thread way through a pipe.
for n, want in [(0, 'af1349b9f5f9a1a6a0404dea36dcc9499bcb25c9adc112b7cc9a93cae41f3262'), (1, '2d3adedff11b61f14c886e35afa036736dcd87a74d27b5c1510225d0f592e213'), (1024, '42214739f095a406f3fc83deb889744ac00df831c10daa55189b5d121c855af7'), (31744, '62b6960e1a44bcc1eb1a611a8d6235b6b4b78f32e7abc4fb4c6cdcce94895c47'), (102400, 'bc3e3d41a1146b069abffad3c0d44860cf664390afce4d9661f7902e7943e085')]:
    d = bytes(i % 251 for i in range(n)); note('b3', go([CORE, 'b3'], d, T).stdout == want.encode() + b'  -\n', n)
if shutil.which('b3sum'):
    for n in [262_144, 524_287, 524_288, 524_289, 1_048_576, 3_000_001, 50_000_000]:
        f = T/'b3'; f.write_bytes(r.randbytes(n)); note('b3', go([CORE, 'b3', str(f)], b'', T).stdout == go(['b3sum', str(f)], b'', T).stdout, n)

# A signal to timeout reaches the command, and what the command started ends too.
p = subprocess.Popen([CORE, 'timeout', '20', 'sh', '-c', 'trap "exit 6" TERM; echo up; while :; do sleep 0.02; done'], stdout=subprocess.PIPE); p.stdout.readline(); p.terminate(); note('timeout', p.wait(5) == 6, 'TERM did not get through', p.returncode)
p = subprocess.Popen([CORE, 'timeout', '-k', '5', '20', 'sleep', '20']); time.sleep(.5); p.terminate(); note('timeout', p.wait() == -15, 'a signal is no time-out', p.returncode)
p = subprocess.Popen([CORE, 'timeout', '-k', '1.5', '20', 'sh', '-c', 'trap "" TERM; echo up; sleep 9'], stdout=subprocess.PIPE); p.stdout.readline(); start = time.time(); p.terminate(); time.sleep(1); p.terminate(); p.wait(); note('timeout', time.time() - start < 2.2, 'a second signal puts off the end', time.time() - start)
mark = f'{random.randrange(10**6) + 1000}.25'; go([CORE, 'timeout', '0.2', 'sh', '-c', f'sleep {mark} & sleep {mark}'], b'', T); time.sleep(.2); note('timeout', subprocess.run(['pgrep', '-f', f'sleep {mark}'], capture_output=True).returncode == 1, 'left a process behind')
t = time.time(); go([CORE, 'sleep', '0.2', '0.1s'], b'', T); note('sleep', .3 <= time.time() - t < 3, 'took', time.time() - t)
# A reader that leaves early ends a long pipe.
p = subprocess.run(f"yes | '{CORE}' tr y n | head -1; yes | '{CORE}' tee '{T}/yes' | head -1", shell=True, capture_output=True, timeout=20); note('tr', p.stdout == b'n\ny\n', p)
p = subprocess.run(f"'{CORE}' env yes | head -1", shell=True, capture_output=True, timeout=20); note('env', p.stdout == b'y\n' and p.stderr == b'', 'the command lost SIGPIPE', p)
end()
