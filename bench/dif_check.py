#!/usr/bin/env python3
"""Random texts and folders through `dif` and GNU diff 3.10 with the same options: output, errors and status have to be equal.

  dif_check.py [COUNT] [SEED]     DIF=/path/to/dif, DIFF=/path/to/gnu/diff, PATCH=/path/to/gnu/patch
  RECORD=FILE dif_check.py        also writes what GNU diff said, for a machine without it
  ANSWERS=FILE dif_check.py       compares with that instead, with the same COUNT and SEED

Of two texts whose lines are all different there is one shortest diff, and both have to write it. Where lines repeat, there
can be several. Then ours has to be a right one: `patch` makes the new file of the old one, and with -d it has no more
lines than the shortest there is, which is worked out here.

Differs on purpose, so it is left out or translated: `dif` writes unified diffs without being asked, its -s counts, its
headers have no times, letters beyond ASCII in names stay as they are, and its own mistakes have their own words."""
import atexit, json, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
DIF = str(Path(os.environ.get('DIF') or Path(__file__).resolve().parent.parent/'bin/dif').resolve())
DIFF = os.environ.get('DIFF', 'diff'); PATCH = os.environ.get('PATCH', 'patch')
says = lambda x: subprocess.run([x, '--version'], capture_output=True, stdin=subprocess.DEVNULL).stdout
GNU = b'GNU diffutils' in says(DIFF); GNU_PATCH = b'GNU patch' in says(PATCH)
ANSWERS = json.load(open(os.environ['ANSWERS'])) if 'ANSWERS' in os.environ else None; RECORD = {}
if not GNU and ANSWERS is None: print('no GNU diff here: only what patch and the shortest diff say is checked')
T = Path(tempfile.mkdtemp(prefix='dif-check.')); atexit.register(lambda: (subprocess.run(['chmod', '-R', 'u+rwX', str(T)]), shutil.rmtree(T, True)))


def run(cmd, d, text=b'', loc='C'):
    p = subprocess.run([str(c) for c in cmd], cwd=d, input=text, capture_output=True, env={'PATH': os.environ['PATH'], 'LC_ALL': loc}, timeout=20); return p.returncode, p.stdout, p.stderr


TIMES = re.compile(rb'(?m)^((?:\x1b\[1m)?(?:---|\+\+\+|\*\*\*) [^\t\n]*)\t(?:20\d\d-\d\d-\d\d [\d:.]{18} [+-]\d{4}|\w{3} \w{3} [ \d]\d [\d:]{8} 20\d\d)(?=\x1b|$)')
def no_times(out): return TIMES.sub(rb'\1', out)


def apart_at(a, b):
    """Where two answers part, to show it."""
    if a[0] != b[0] or a[2] != b[2]: return f'GNU {a[0]} {a[2][:200]!r} ours {b[0]} {b[2][:200]!r}'
    k = next((k for k, (x, y) in enumerate(zip(a[1], b[1])) if x != y), min(len(a[1]), len(b[1]))); return f'at {k}: GNU {a[1][max(0, k-60):k+60]!r} ours {b[1][max(0, k-60):k+60]!r}'


def gnu(key, args, d, text=b'', loc='C'):
    """What GNU diff says, from here or from the file of answers. None if nobody knows."""
    if ANSWERS is not None: a = ANSWERS.get(key); return a and tuple(a)
    if not GNU: return None
    c, o, e = run([DIFF, *args], d, text, loc); a = (c, brief(no_times(o)), brief(e.replace(b'diff: ', b'dif: '))); RECORD[key] = a; return a


def brief(b): return b.decode('latin1')
def ours(args, d, text=b'', loc='C'): c, o, e = run([DIF, *args], d, text, loc); return (c, brief(o), brief(e)), o


BLANKS = [b' ', b'  ', b'\t', b' \t', b'\r', b'\x0b', b'\x0c']
WORDS = [b'alpha', b'Beta', b'x', b'{', b'}', b'if', b'0', b'.', b'..', b'\\', b'#def', b'-- a', b'++ b', b'* c', b'\xc3\xa9', '日本'.encode(), b'\x01', b'\xff', b'\x7f', b'a\bb']


def line(r, k=None):
    """A line that no other is equal to, or with no `k` one of a few that repeat."""
    if k is None: return r.choice([b'', b'', b'a', b'b', b'}', b'  a', b'A', b'a ', b'.', b'\t', b'a\tb', b'a       b'])
    w = [r.choice(WORDS) for _ in range(r.randint(0, 4))] + [b'n%d' % k]; r.shuffle(w)
    s = b''.join(x + (r.choice(BLANKS) if r.random() < .3 else b' ') for x in w)
    return (b'' if r.random() < .6 else r.choice([b' ', b'\t', b'    '])) + (s if r.random() < .3 else s.rstrip()) + (b' long' * r.randint(0, 40) if r.random() < .1 else b'')


def nudge(r, s):
    """The same line in the eyes of some option."""
    k = r.randrange(8)
    if k == 0: return s + r.choice(BLANKS)
    if k == 1: return s.replace(b' ', b'  ', 1)
    if k == 2: return s.replace(b' ', b'', 1)
    if k == 3: return s.swapcase() if s.isascii() else s
    if k == 4: return s.expandtabs(8) if s.isascii() and b'\r' not in s and b'\b' not in s else s
    if k == 5: return s + b'\r'
    if k == 6: return b' ' + s
    return s.replace(b'\t', b' ')


def texts(r, apart):
    n = r.choice([0, 1, 2, 5, 12, 30, 60]); fresh = iter(range(1000)); new = lambda: line(r, next(fresh) if apart else None)
    a = [new() for _ in range(n)]
    # Empty lines all look alike, so each stands between two that don't, and only one side of it changes.
    if apart and r.random() < .5: a = [x for l in a for x in ([l, b''] if r.random() < .3 else [l])]
    b = []; i = 0; rate = r.choice([.05, .15, .4])
    while i < len(a) or (i == len(a) and r.random() < .3):
        x = r.random()
        if x < rate and i < len(a) and a[i] != b'':
            k = r.randrange(5)
            if k == 0: i += r.randint(1, 3) if not apart else 1; continue
            if k == 1: b.append(new()); i += 1; continue
            if k == 2: b += [new() for _ in range(r.randint(1, 3))]
            if k == 3 and i and a[i-1] != b'' and b and b[-1] == a[i-1]: b += [b''] * r.randint(1, 2)
            if k == 4: b.append(nudge(r, a[i])); i += 1; continue
        if i < len(a): b.append(a[i])
        i += 1
    if r.random() < .05: b = []
    join = lambda l: b'\n'.join(l) + (b'\n' if l and r.random() < .85 else b'')
    a, b = join(a), join(b)
    if r.random() < .06: a = a.replace(b'\n', b'\r\n')
    return a, b


FOLDS = ['-w', '-b', '-Z', '-E', '-i', '--strip-trailing-cr']


def folded(text, o):
    """The lines of a text as the options see them."""
    if '--strip-trailing-cr' in o: text = text.replace(b'\r\n', b'\n')
    parts = text.split(b'\n'); last = parts.pop(); out = [(p, True) for p in parts] + ([(last, False)] if last else []); ws = b' \t\r\x0b\x0c'; res = []
    for l, end in out:
        if '-i' in o: l = l.lower() if l.isascii() else bytes(c + 32 if 65 <= c <= 90 else c for c in l)
        if '-w' in o: l = l.translate(None, ws)
        elif '-b' in o: l = re.sub(rb'[ \t\r\x0b\x0c]+', b' ', l.rstrip(ws))
        else:
            if '-Z' in o: l = l.rstrip(ws)
            if '-E' in o:
                q = b''; stop = False
                for c in l:
                    stop = stop or c in b'\r\b'; q += b' ' * (8 - len(q) % 8) if c == 9 and not stop else bytes([c])
                l = q
        res.append((l, end or bool({'-w', '-b', '-Z'} & set(o))))
    return res


def shortest(a, b):
    """How many lines a shortest diff changes."""
    row = [0] * (len(b) + 1)
    for x in a:
        old = 0
        for j, y in enumerate(b, 1): old, row[j] = row[j], old + 1 if x == y else max(row[j], row[j-1])
    return len(a) + len(b) - 2 * row[-1]


def one(seed):
    r = random.Random(f'{SEED}/{seed}'); d = T/f'f{seed}'; d.mkdir(); out = []; apart = r.random() < .7; a, b = texts(r, apart); say = f'file {seed}'
    if r.random() < .03: a, b = a + b'\0\n', b
    (d/'old').write_bytes(a); (d/'new').write_bytes(b)
    style = r.choice([[], [], [], ['-u'], ['-c'], ['-c'], ['--normal'], ['--normal'], ['-y'], ['-y'], ['-e'], ['-n'], ['-q']]); n = r.choice(['0', '1', '2', '5', '100']); kind = style[0][1] if style else 'u'
    if kind == 'u' and r.random() < .5: style = r.choice([['-U', n], ['-U'+n], ['--unified='+n], ['-u'+n]])
    if kind == 'c' and r.random() < .5: style = r.choice([['-C', n], ['--context='+n]])
    if kind == 'y': style += [x for x in (['-W', str(r.randint(1, 140))], ['--left-column'], ['--suppress-common-lines']) if r.random() < .5 for x in x]
    folds = r.sample(FOLDS, r.choice([0, 0, 0, 1, 1, 2])); skips = [x for x in (['-B'], ['-I', r.choice(['^a', 'n[0-9]*5', '^$', '\\(x\\|if\\)', '}$'])]) if r.random() < .2 for x in x]; more = []
    if r.random() < .25: more += ['-a']
    if r.random() < .2: more += ['-d']
    if r.random() < .25: more += r.choice([['-p'], ['-F', '^[a-z]'], ['-F', 'n[0-9]*3']]) if kind in 'uc' else []
    if r.random() < .15: more += ['--color=always']
    if r.random() < .1: more += ['--horizon-lines=0']
    if r.random() < .15: more += ['--suppress-blank-empty']
    if r.random() < .15: more += ['--report-identical-files']
    if r.random() < .3: more += ['--label', 'x y', '--label=new'][:r.choice([2, 3])]
    loc = 'C.UTF-8' if r.random() < .3 else 'C'; args = style + folds + skips + more; r.shuffle(more); names = r.choice([['old', 'new']] * 4 + [['-', 'new'], ['old', '-']]); text = {'-': a, 'old': b}[names[0]] if '-' in names else b''
    his = gnu(say, [*(['-u'] if not style else []), *args, *names], d, text, loc); mine, full = ours([*args, *names], d, text, loc)
    # With -Z, GNU's forgets -E. Its manual doesn't say so, and here both count.
    if '-E' in folds and '-Z' in folds and not {'-w', '-b'} & set(folds): his = None
    if his and mine == his: out.append((True,))
    # Where empty lines repeat there can be several, too.
    elif his and apart and len(set(folded(a, args))) == len(folded(a, args)): out.append((False, say, args, loc, apart_at(his, mine)))
    elif his: out.append((mine[0] == his[0] or '-d' not in args and bool(skips), say, args, 'status', his[0], mine[0])); out.append((None, 'another diff that is as good'))
    if b'\0' in a + b: return out
    x, y = folded(a, args), folded(b, args)
    if not skips: out.append((mine[0] == (2 if kind == 'e' and x != y and not (a + b'\n').endswith(b'\n\n') and (a and a[-1:] != b'\n' or b and b[-1:] != b'\n') else int(x != y)) or kind == 'e', say, args, 'status by itself', mine[0]))
    # The same call as a patch, plain, so that nothing but the options about lines counts.
    way, front = r.choice([(['-u'], ['-u']), (['-U0'], ['-u']), (['-c'], ['-c']), (['--normal'], ['-n'])]); code, diff, _ = run([DIF, *way, *folds, '-a', '--label=f', '--label=f', 'old', 'new'], d)
    # A context diff leaves out a side without changes. Apple's patch can't read that, and none can if the lines around differ in
    # what doesn't count.
    if code == 1 and not skips and (way != ['-c'] or GNU_PATCH and not folds):
        (d/'f').write_bytes(a.replace(b'\r\n', b'\n') if '--strip-trailing-cr' in folds else a); c, o, e = run([PATCH, '-s', '-F0', '-N', *front, *(['--binary'] if GNU_PATCH else []), 'f'], d, diff); got = (d/'f').read_bytes()
        out.append((c == 0 and folded(got, folds) == y and (folds or got == b), say, 'patch', way, folds, c, o[:200], e[:200], diff[:300]))
    code, script, _ = run([DIF, '-n', '-d', *folds, '-a', 'old', 'new'], d); changed = 0; at = 0
    while at < len(script):
        end = script.index(b'\n', at); w = script[at:end]; count = int(w.split()[1]); changed += count; at = end + 1
        for _ in range(count if w[:1] == b'a' else 0): k = script.find(b'\n', at); at = len(script) if k < 0 else k + 1
    out.append((changed == shortest(x, y), say, '-d', folds, 'changes', changed, 'and the shortest', shortest(x, y))); shutil.rmtree(d); return out


NAMES = ['a.c', 'b.o', 'with blank', 'q"uote', 'back\\slash', 'z', 'README', '.hidden', 'src', 'src.old', 'lib', 'deep', '-dash', 'x~', '10', '9', '_u', 'tab\there', '[b]']


def grow(r, d, depth=0):
    d.mkdir()
    for n in r.sample(NAMES, r.randint(0, 7)):
        k = r.random()
        if k < .3 and depth < 3: grow(r, d/n, depth + 1)
        elif k < .34: os.mkfifo(d/n)
        elif k < .4: os.symlink(r.choice(['z', '.', '..', 'nowhere', 'a.c']), d/n)
        elif k < .44: (d/n).write_bytes(b'\0bin%d' % r.randrange(3))
        else: (d/n).write_bytes(b''.join(b'%d %s\n' % (i, r.choice([b'x', b'x', b'x', b'Y', b'y ']) if i == 5 or r.random() < .04 else b'x') for i in range(r.choice([0, 1, 9, 30]))))


def alter(r, d):
    for p in sorted(d.rglob('*')):
        if not p.exists() and not p.is_symlink(): continue
        k = r.random()
        if k > .3 or p.is_symlink(): continue
        if p.is_dir(): k < .06 and shutil.rmtree(p); continue
        if not p.is_file() or k < .05: p.unlink(); continue
        if k < .08: p.unlink(); r.choice([lambda: p.mkdir(), lambda: os.mkfifo(p), lambda: os.symlink('z', p)])(); continue
        t = p.read_bytes().split(b'\n'); i = r.randrange(len(t)); t[i:i+1] = r.choice([[b'fresh'], [b'fresh', b'more'], [t[i] + b' '], [t[i].upper()], [b'', t[i]]]); p.write_bytes(b'\n'.join(t))
    for f in [d] + sorted(p for p in d.rglob('*') if p.is_dir() and not p.is_symlink()):
        if r.random() < .3: n = f/r.choice(['added', 'zz new', 'm']); n.exists() or r.choice([lambda: n.write_bytes(b'1\n2\n'), lambda: grow(r, n, 2)])()


def many(seed):
    r = random.Random(f'{SEED}/many/{seed}'); d = T/f'd{seed}'; d.mkdir(); out = []; say = f'folder {seed}'; grow(r, d/'A'); shutil.copytree(d/'A', d/'B', symlinks=True, copy_function=lambda a, b: os.mkfifo(b) if Path(a).is_fifo() else shutil.copy2(a, b)) if not any(p.is_fifo() for p in (d/'A').rglob('*')) else subprocess.run(['cp', '-R', str(d/'A'), str(d/'B')], check=True); alter(r, d/'B')
    if r.random() < .1: shutil.rmtree(d/'B')
    (d/'ex').write_text('*.o\n\nsr?  \n')
    style = r.choice([[], [], ['-c'], ['--normal'], ['-y', '-W', '40'], ['-q'], ['-q'], ['-n'], ['--brief']]); args = style + [x for p, x in ((.75, ['-r']), (.4, ['-N']), (.15, ['-P']), (.2, ['-x', r.choice(['*.o', 'src*', '[a-m]*', '?', '.*', '[!s]*', '*\\"*', '\\[b\\]', '[[:digit:]]*'])]), (.15, ['-X', 'ex']), (.15, ['-S', r.choice(['b', 'src', '_'])]), (.2, ['-w']), (.15, ['-B']), (.15, ['-i']), (.15, ['--report-identical-files']), (.1, ['--color=always']), (.15, ['-a'])) if r.random() < p for x in x]
    # GNU's asks where a link leads that isn't there, so -N and links as links don't go together there.
    if r.random() < .3 and '-N' not in args and '-P' not in args: args.append('--no-dereference')
    names = [r.choice(['A', 'A/', './A']), r.choice(['B', 'B', 'B//'])]
    if r.random() < .1: names.reverse()
    his = gnu(say, [*(['-u'] if not style else []), *args, *names], d); mine, full = ours([*args, *names], d)
    if his:
        # Without a style, the line in front of each file doesn't have GNU's -u.
        if not style and his[1]: c, o, e = run([DIF, '-u', *args, *names], d); mine2 = (c, brief(o), brief(e)); out.append((o.replace(b'diff -u', b'diff') == full, say, 'the usual style by name')); mine = mine2
        out.append((mine == his, say, args, names, apart_at(his, mine)))
    # As a patch it makes a copy of the one folder into the other, where both have nothing but texts.
    plain = lambda f: {str(p.relative_to(f)): p.read_bytes() for p in f.rglob('*') if p.is_file() and not p.is_symlink()} if f.exists() else {}
    odd = lambda f: any(p.is_symlink() or not (p.is_file() or p.is_dir()) for p in f.rglob('*')) or any(b'\0' in t for t in plain(f).values())
    if (d/'B').exists() and GNU_PATCH and not odd(d/'A') and not odd(d/'B') and not any((d/'A'/p).is_dir() != (d/'B'/p).is_dir() for p in {str(p.relative_to(f)) for f in (d/'A', d/'B') for p in f.rglob('*')} if (d/'A'/p).exists() and (d/'B'/p).exists()):
        c, diff, e = run([DIF, '-rN', 'A', 'B'], d); shutil.copytree(d/'A', d/'C'); q = run([PATCH, '-s', '-p1', '-d', 'C'], d, diff) if diff else (0,); there = lambda f: {k: v for k, v in plain(f).items() if v}
        out.append((q[0] == 0 and there(d/'C') == there(d/'B'), say, 'a folder as a patch', q, diff[:300]))
    subprocess.run(['chmod', '-R', 'u+rwX', str(d)]); shutil.rmtree(d); return out


def by_hand():
    out = []; d = T/'hand'; d.mkdir(); w = lambda n, t: ((d/n).parent.mkdir(parents=True, exist_ok=True), (d/n).write_bytes(t))
    def want(what, args, code, stdout=None, stderr=b'', text=b''):
        c, o, e = run([DIF, *args], d, text); out.append((c == code and (stdout is None or o == stdout) and (stderr is None or stderr in e), what, args, c, o[:300], e[:300]))
    w('a', b'1\n2\n3\n'); w('b', b'1\nx\n3\n4\n'); w('f/s/g', b'1\n'); w('g/s/g', b'2\n'); w('f/h', b'1\n'); w('e', b''); w('bin', b'\0'); w('f/\xc3\xa9'.encode('latin1').decode(), b'1\n'); w('g/\xc3\xa9'.encode('latin1').decode(), b'2\n')
    text = b'--- a\n+++ b\n@@ -1,3 +1,4 @@\n 1\n-2\n+x\n 3\n+4\n'
    want('a unified diff without being asked', ['a', 'b'], 1, text); want('from standard input', ['-', 'b'], 1, text.replace(b'--- a', b'--- -'), text=b'1\n2\n3\n'); want('equal', ['a', 'a'], 0, b''); want('equal by name', ['--report-identical-files', 'a', 'a'], 0, b'Files a and a are identical\n')
    for s in ('-s', '--short'): want('-s counts', [s, 'a', 'b'], 1, b'+2 -1\n'); want('-s of equal ones', [s, 'a', 'a'], 0, b''); want('-s in folders', [s, '-r', 'f', 'g'], 1, b'Only in f: h\n+1 -1 g/s/g\n+1 -1 g/\xc3\xa9\n')
    want('-s counts what counts', ['-s', '-I', '^4', 'a', 'b'], 1, b'+1 -1\n'); w('c', b'1 \n2\n3\n\n'); want('-s with -w and -B', ['-s', '-wB', 'a', 'c'], 0, b''); want('-s with -w', ['-sw', 'a', 'c'], 1, b'+1 -0\n')
    want('the old long name', ['--around', '0', 'a', 'b'], 1, b'--- a\n+++ b\n@@ -2 +2 @@\n-2\n+x\n@@ -3,0 +4 @@\n+4\n'); want('names beyond ASCII', ['-rx', 's', 'f', 'g'], 1, b"Only in f: h\ndiff -rx s f/\xc3\xa9 g/\xc3\xa9\n--- f/\xc3\xa9\n+++ g/\xc3\xa9\n@@ -1 +1 @@\n-1\n+2\n")
    want('a file that is not there', ['a', 'nope'], 2, b'', b'dif: nope: No such file or directory\n'); want('neither is there', ['no', 'nope'], 2, b'', b'dif: no: No such file or directory\ndif: nope: No such file or directory\n'); want('both have to be there', ['-N', 'no', 'nope'], 2, b'', b'dif: no:')
    want('-N', ['-N', 'e', 'nope'], 0, b''); want('-P is for the old side', ['-P', 'nope', 'e'], 0, b''); want('and not for the new', ['-P', 'e', 'nope'], 2, b'', b'nope'); want('binary', ['a', 'bin'], 1, b'Binary files a and bin differ\n'); want('binary by name', ['-q', 'a', 'bin'], 1, b'Files a and bin differ\n')
    first, second = (run([DIF, 'a', x], d)[1] for x in 'be'); want('--from-file', ['--from-file=a', 'b', 'e'], 1, first + second); want('--from-file with itself', ['--from-file', 'a', 'a'], 0, b''); want('--from-file goes on', ['--from-file=a', 'nope', 'b'], 2, first, b'nope')
    first, second = (run([DIF, x, 'a'], d)[1] for x in 'be'); want('--to-file', ['--to-file', 'a', 'b', 'e'], 1, first + second); want('--to-file, folders', ['--to-file=g', '-rq', 'f'], 1, run([DIF, '-rq', 'f', 'g'], d)[1]); want('--horizon-lines', ['--horizon-lines=9', 'a', 'b'], 1, text)
    for bad in (['--from-file=a'], ['--from-file=a', '--to-file=b', 'e'], ['--horizon-lines=x', 'a', 'b'], ['a'], ['a', 'b', 'e'], ['--nope', 'a', 'b'], ['-u', '-c', 'a', 'b'], ['-k', 'a', 'b'], ['-U', 'x', 'a', 'b'], ['-W0', '-y', 'a', 'b'], ['--color=yes', 'a', 'b'], ['-I', '\\(', 'a', 'b'], ['a', 'b', '-U'], ['--brief=1', 'a', 'b'], ['-X', 'nope', 'f', 'g'], ['--label=a', '--label=b', '--label=c', 'a', 'b'], ['-', 'f'], []): want('a mistake', bad, 2, b'', b'dif: ')
    want('a word after --', ['--', '-a', 'b'], 2, b'', b'dif: -a: No such'); want('help', ['--help'], 0); want('version', ['--version'], 0, None); want('version, short', ['-V'], 0, None); want('no color in a pipe', ['--color', 'a', 'b'], 1, text)
    p = subprocess.run(['bash', '-c', f'"{DIF}" <(printf "1\\n") <(printf "2\\n") | tail -n 3'], cwd=d, capture_output=True); out.append((p.stdout == b'@@ -1 +1 @@\n-1\n+2\n', 'pipes with names', p.stdout, p.stderr))
    p = subprocess.run(['bash', '-c', f'yes | head -n 400000 > big; "{DIF}" -N big nope | head -n 1; echo ${{PIPESTATUS[0]}}'], cwd=d, capture_output=True); out.append((p.stdout in (b'--- big\n1\n', b'--- big\n141\n'), 'a reader that leaves', p.stdout, p.stderr))
    # What must never count as equal, and streams.
    os.symlink('f', d/'link'); os.symlink('f', d/'link2'); os.symlink('g', d/'link3'); w('f/a', b'1\n2\n3\n')
    want('a link to a folder is a link', ['-q', '--no-dereference', 'link', 'f/a'], 1, b'File link is a symbolic link while file f/a is a regular file\n'); want('and as the second', ['-q', '--no-dereference', 'f/a', 'link'], 1, b'File f/a is a regular file while file link is a symbolic link\n'); want('but else a folder', ['-q', 'link', 'f/a'], 0, b'')
    want('equal links', ['--no-dereference', 'link', 'link2'], 0, b''); want('other links', ['--no-dereference', 'link', 'link3'], 1, b'Symbolic links link and link3 differ\n')
    if sys.platform != 'darwin': os.symlink(b'\xff', d/'raw1'); os.symlink(b'\xfe', d/'raw2'); want('links beyond UTF-8', ['--no-dereference', 'raw1', 'raw2'], 1, b'Symbolic links raw1 and raw2 differ\n')
    want('standard input twice', ['--report-identical-files', '-', '-'], 0, b'Files - and - are identical\n', text=b'abc\n'); want('twice in columns', ['-y', '-W', '20', '-', '-'], 0, b'abc\tabc\n', text=b'abc\n'); want('twice, but -q', ['-q', '-', '-'], 0, b'', text=b'abc\n')
    want('-q of equal streams', ['-q', '-', 'a'], 0, b'', text=b'1\n2\n3\n'); want('-q of a longer one', ['-q', 'a', '-'], 1, b'Files a and - differ\n', text=b'1\n2\n3\n4\n'); want('-q says so', ['-q', '--report-identical-files', '-', 'a'], 0, b'Files - and a are identical\n', text=b'1\n2\n3\n'); want('-q and nothing there', ['-q', '-', 'nope'], 2, b'', b'dif: nope: No such file or directory\n', text=b'1\n'); want('-q of two streams', ['-q', '/dev/null', '-'], 0, b'')
    for how, code, said in (('( read -r x; "$0" -q - a ) < a', 1, b'Files - and a differ\n'), ('"$0" -q - a < a', 0, b''), ('yes | "$0" -q - /dev/null', 1, b'Files - and /dev/null differ\n'), ('yes | "$0" -q a -', 1, b'Files a and - differ\n'), ('"$0" -q <(yes) <(yes n)', 1, None), ('"$0" -q <(seq 99999) <(seq 99999)', 0, b'')):
        p = subprocess.run(['bash', '-c', how, DIF], cwd=d, capture_output=True, timeout=20); out.append((p.returncode == code and said in (None, p.stdout), 'streams', how, p))
    big = [b'line %d\n' % i for i in range(200_000)]; new = big[:]; new[77:78] = []; new[100_000] = b'other\n'; new[-1] = b'the end'; w('o', b''.join(big)); w('n', b''.join(new))
    for way, front in (([], '-u'), (['-w'], '-u'), (['-c'], '-c'), (['--normal'], '-n')): diff = run([DIF, *way, 'o', 'n'], d)[1]; w('p', b''.join(big)); q = run([PATCH, '-s', front, 'p'], d, diff); out.append((q[0] == 0 and (d/'p').read_bytes() == b''.join(new), 'a large file', way, q, len(diff)))
    # More folders and files than one worker takes, and some that nobody may read.
    r = random.Random(5); wide = {}
    for i in range(400): n = f'{i % 40}/{i % 7}/file{i}'; t = b''.join(b'%d\n' % r.randrange(9) for _ in range(20)); w('one/'+n, t); k = i % 5 == 0; w('two/'+n, t + b'new\n' if k else t); wide[n] = k
    c, o, e = run([DIF, '-rq', 'one', 'two'], d); out.append((o.decode() == ''.join(f'Files one/{n} and two/{n} differ\n' for n in sorted((n for n, k in wide.items() if k), key=lambda n: n.split('/'))), 'the order of many', o[:300])); c, o, e = run([DIF, '-r', 'one', 'two'], d); q = run([PATCH, '-s', '-p1', '-d', 'one'], d, o); out.append((q[0] == 0 and run([DIF, '-r', 'one', 'two'], d) == (0, b'', b''), 'many files as a patch', q))
    if os.getuid(): (d/'f/h').chmod(0); w('g/h', b'2\n'); want('one that nobody may read', ['-rq', 'f', 'g'], 2, None, b'dif: f/h: Permission denied\n'); (d/'f/h').chmod(0o644); (d/'f/s').chmod(0); want('a folder that nobody may read', ['-rq', 'f', 'g'], 2, None, b'dif: f/s: Permission denied\n'); (d/'f/s').chmod(0o755)
    return out


bad, good, other = [], 0, 0
with ThreadPoolExecutor(int(os.environ.get('JOBS', os.cpu_count() or 4))) as pool:
    hand = pool.submit(by_hand)
    for part in [*pool.map(one, range(N)), *pool.map(many, range(N // 3)), hand.result()]:
        for c in part:
            if c[0] is None: other += 1
            elif c[0]: good += 1
            else: bad.append(c[1:])
if 'RECORD' in os.environ: json.dump(RECORD, open(os.environ['RECORD'], 'w'))
print(f'{good + len(bad)} checks, {len(bad)} wrong; {other} times another diff than GNU\'s where lines repeat' + ('' if GNU or ANSWERS else ' (no GNU diff)') + ('' if GNU_PATCH else ' (no GNU patch)'))
for b in bad[:int(os.environ.get('SHOW', 12))]: print('  ', *(str(x)[:700] for x in b))
sys.exit(bool(bad))
