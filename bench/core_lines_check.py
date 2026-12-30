#!/usr/bin/env python3
"""Random calls of what `core` does with lines and bytes beside the system's tools: head -c, tail -c and several files,
cat -n and its like, sort by fields, paste, comm, column, fold, strings, wc -m, and the options of ls, df and du that GNU and macOS
have in common. Output and success have to be equal.

core_lines_check.py [CALLS] [SEED]. BIG=80000 makes every file so many lines long, for the parallel code."""
import atexit, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CORE = str(Path(os.environ.get('CORE') or Path(__file__).resolve().parent.parent/'bin/core').resolve())
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); BIG = int(os.environ.get('BIG', 0))
MAC = sys.platform == 'darwin'; pick = lambda *x: r.choice(x)
T = Path(tempfile.mkdtemp(prefix='core-lines-')).resolve(); atexit.register(shutil.rmtree, T, True)
ENV = {**os.environ, 'LC_ALL': 'C'}; UTF8 = {**ENV, 'LC_ALL': 'en_US.UTF-8' if MAC else 'C.UTF-8'}

WORDS = ['a', 'b', 'B', 'Ab', 'aB', '', '10', '9', '-3', '1.5', '1.50', '007', '-0', '0', '.5', '-.5', '0.0', '1.', '1K', '1.5K', '900K', '1M', '2G', '-1K', '0K', '12345678901234567890', '12345678901234567891', '0.12345678901234567', '0.12345678901234568', 'v1.2', 'v1.10', 'v1.9.3', 'x-1.0.tar.gz', 'x-1.0~rc1.tar.gz', 'x-1.0a', '.hid', '..', '.', 'file9', 'file10', 'file09', 'abcdefghij', 'abcdefghik', '-', '_']
def field(): return r.choice(WORDS)
def table(sep, n): return ''.join(sep.join(field() for _ in range(r.choice([1, 2, 3, 3, 4]))) + '\n' for _ in range(n))
def text(ends=True):
    n = BIG or pick(0, 1, 2, 5, 40, 3000)
    s = ''.join(pick('', '', 'a', ' ', 'x\ty', 'line two', 'é ü', 'z' * 70, '\x01\x7f') + '\n' for _ in range(n))
    return s + ('' if ends else pick('', 'end'))
def file(s): global nr; nr += 1; p = T/f'f{nr}'; p.write_bytes(s if isinstance(s, bytes) else s.encode()); return str(p)
nr = 0
V = 'n' if MAC else 'V'  # macOS orders versions in another way, such as `1.` before `1K`. core does it as GNU's.

def key(sep):
    f = pick(1, 1, 2, 2, 3); k = str(f) + pick('', '', '', '.2'); own = pick('', '', 'n', 'r', 'nr', 'f', 'h', V, 'b', 'hr')
    if own == 'b' and sep: own = ''
    return k + own + pick('', f',{f}', f',{f + 1}', f',{f}.3')

def call():
    t = r.randrange(11); env = ENV; data = b''
    if t < 4:
        sep = pick('', '', ':', '|', '\t'); f = file(table(sep or pick(' ', '  ', '\t'), BIG or pick(0, 1, 3, 30, 2000)))
        a = ['sort', *([] if not sep else ['-t', sep]), *[x for _ in range(pick(0, 1, 1, 1, 2)) for x in ('-k', key(sep))]]
        a += pick([], [], ['-n'], ['-r'], ['-h'], ['-hr'], ['-' + V], ['-f'], ['-s'], ['-u'], ['-u', '-r'], ['-b']); a += [f, *([file(table(sep or ' ', 5))] if r.random() < .1 else [])]
        letters = ''.join(x for x in a[:-1] if x.startswith('-') or x[:1].isdigit())
        if sum(x in letters for x in 'nhVf') > 1 and not any(x[:1].isdigit() for x in a[:-1]): return call()
        return a, a, data, env
    if t == 4:
        n = pick('1', '7', '4095', '65536', '70000', '1000000'); fs = [file(text(False)) for _ in range(pick(1, 1, 2))]
        a = pick(['head', '-c', n], ['tail', '-c', n], ['tail', '-c', '+' + n], ['tail', '-n', '+' + pick('0', '1', '3', '2999')], ['tail', '-n', pick('1', '5', '3000')], ['head', '-n', pick('1', '5', '3000')])
        if r.random() < .3: return a, a, text(False).encode(), env
        return [*a, *fs], [*a, *fs], data, env
    if t == 5:
        o = pick(['-n'], ['-b'], ['-s'], ['-v'], ['-e'], ['-t'], ['-n', '-s'], ['-be'], ['-vet'], ['-bs'], ['-ne']); f = file(text(MAC is False)); a = ['cat', *o, f]
        if not MAC and 'b' in o[0] and 'e' in o[0]: return call()  # GNU's leaves out the blanks in front of an empty line.
        return a, a, data, env
    if t == 6:
        o = pick([], ['-s'], ['-d', ','], ['-d', ',;'], ['-sd', '+'], ['-d', '\\0'], ['-s', '-d', '\\t\\n'])
        if r.random() < .5: d = text().encode(); a = ['paste', *o, *['-'] * (1 if 's' in ''.join(o[:1]) else pick(1, 2, 3))]; return a, a, d if 's' not in ''.join(o[:1]) else d or b'x\n', env
        a = ['paste', *o, file(text() or 'x\n'), file(text() or 'x\n')]; return a, a, data, env
    if t == 7:
        s = [sorted(pick('a', 'b', 'c', 'dd', 'é', '') + str(r.randrange(50)) for _ in range(BIG or pick(0, 3, 60))) for _ in range(2)]
        a = ['comm', *pick([], ['-12'], ['-23'], ['-13'], ['-3'], ['-1']), *[file(''.join(sorted((x + '\n' for x in q), key=str.encode))) for q in s]]; return a, a, data, env
    if t == 8:
        a = ['fold', *pick([], ['-w', '5'], ['-w', '12'], ['-s', '-w', '9'], ['-b', '-w', '4'], ['-w', '80', '-s']), file(text(False).replace('\x01', '').replace('\x7f', ''))]
        plain = 'b' in ''.join(a[1:2]); return a, a, data, ENV if plain or not MAC else UTF8
    if t == 9:
        if MAC and r.random() < .5:
            sep = pick('', '|'); a = ['column', '-t', *(['-s', sep] if sep else []), file(table(sep or ' ', BIG and 300 or 20).replace('_', 'é'))]; return a, a, data, UTF8
        a = ['wc', *pick(['-m'], ['-lm'], ['-lwm']), file(text())]; return a, a, data, UTF8
    f = file(r.randbytes(pick(0, 5, 3000, 70_000)).replace(b'\x0c', b'') + b'hello there\n'); o = pick([], ['-n', '6'], ['-n', '1'])
    return ['strings', *o, f], ['strings', '-a', *o, f], data, env

def same(a, x, y):
    if a[0] == 'df': x, y = [re.sub(rb' +\d+( +\d+%)', rb' N\1', o) for o in (x, y)]  # others write to the disk meanwhile
    if a[0] == 'wc': return x.split() == y.split()
    # A tab is part of a text for GNU's and not for macOS's.
    if a[0] == 'strings' and MAC: least = int(a[2]) if '-n' in a else 4; return [p for l in x.split(b'\n') for p in l.split(b'\t') if len(p) >= max(least, 1)] == [p for p in y.split(b'\n') if p]
    return x == y

def run(job):
    a, b, data, env = job
    x = subprocess.run([CORE, *a], input=data, capture_output=True, env=env, cwd=T); y = subprocess.run(b, input=data, capture_output=True, env=env, cwd=T)
    return same(a, x.stdout, y.stdout) and (x.returncode == 0) == (y.returncode == 0), a, x.stdout, y.stdout, x.stderr[:200], y.stderr[:200], data[:300]

# Fixed: a folder with a link, a large file and times.
D = T/'d'; (D/'sub/deep').mkdir(parents=True); (D/'big').write_bytes(b'z' * 5_000_000); (D/'sub/deep/f').write_bytes(b'q' * 1_200_000); (D/'l').symlink_to('big'); (D/'ld').symlink_to('sub'); (D/'dead').symlink_to('none'); os.link(D/'big', D/'hard')
for p in [D/'big', D/'sub/deep/f', D/'sub/deep', D/'sub', D]: os.utime(p, ns=(10**18, 1_100_000_000_123_456_789))
fixed = [['ls', *o, 'd'] for o in (['-p'], *([['-lp']] if MAC else []))] + [['ls', *o, 'd/sub', 'd/ld'] for o in (['-L'], ['-Lp'], ['-ldL'])] + [['du', *o, 'd'] for o in (['-sm'], ['-m'], ['-csk'], ['-xsk'], ['-xkd1'], ['-chd1'] if MAC else ['-ck'])]
fixed += [['du', '-csm', 'd/sub', 'd/big', 'd/hard']] + ([['ls', '-lT', 'd'], ['ls', '-laT', 'd/big'], ['df', '-Pg', '/'], ['df', '-Pm', '/'], ['df', '-gP', '/']] if MAC else [])
jobs = [(a, a, b'', ENV) for a in fixed] + [call() for _ in range(N)]
if not MAC:
    for s in ['full-iso', 'long-iso', '+%F', '+%T.%N', '+%%N %s']: jobs.append((['ls', '-l', '--time-style=' + s, 'd/big', 'd/sub/deep/f'], ['ls', '-l', '--time-style=' + s, 'd/big', 'd/sub/deep/f'], b'', ENV))
with ThreadPoolExecutor(6) as ex: out = list(ex.map(run, jobs))
def spaced(o): return b' '.join(o.split())
bad = [o for o in out if not o[0] and not (o[1][0] == 'ls' and not MAC and spaced(o[2]) == spaced(o[3]))]
# What core has to refuse, and pipes that nobody reads to the end.
for a in [['head', '-c', 'x'], ['head', '-c', '1', '-n', '1'], ['sort', '-k', '0'], ['sort', '-k', '2x'], ['sort', '-nV'], ['sort', '-t', 'ab'], ['wc', '-cm'], ['column'], ['fold', '-w', '0'], ['ls', '-LR'], ['ls', '--time-style=x'], ['comm', 'a'], ['cat', '-x'], ['tail', '-f', 'd/big']]:
    x = subprocess.run([CORE, *a], input=b'', capture_output=True, cwd=T); out.append(x)
    if x.returncode != 2 or x.stdout or not x.stderr: bad.append((False, a, x.stdout, b'(refused)', x.stderr, x.returncode, b''))
for c in ['yes | $C head -c 100000 | wc -c', 'yes | $C paste - - | head -1', 'yes | $C cat -n | head -1', 'yes a | $C fold -w 1 | head -2', 'seq 300000 | $C tail -c 70000 | cksum', 'seq 300000 | $C tail -n 90000 | cksum']:
    x, y = [subprocess.run(['sh', '-c', c.replace('$C', q)], capture_output=True, timeout=20).stdout for q in (CORE, '')]; out.append(x)
    if x != y: bad.append((False, c, x, y, b'', b'', b''))
print(f'{len(out)} calls, {len(bad)} different')
for o in bad[:int(os.environ.get('SHOW', 8))]:
    print([str(w).replace(str(T), 'T') for w in o[1]] if isinstance(o[1], list) else o[1]); print('  core ', o[2][:300], o[4], '\n  usual', o[3][:300], o[5])
    if len(o[1]) and isinstance(o[1], list) and len(o[2]) < 400: print('  input', Path(o[1][-1]).read_bytes()[:300] if o[1][-1].startswith(str(T)) else o[6])
sys.exit(bool(bad))
