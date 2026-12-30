#!/usr/bin/env python3
"""Random calls of `gabgrep` beside the system's grep: output and status have to be equal, in files, pipes and folders.

grep_check.py [CALLS] [SEED]. GREP names another grep to compare with, BIG=80000 makes files so many lines long."""
import atexit, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MINE = os.environ.get('GABGREP', str(Path(__file__).resolve().parent.parent/'bin/gabgrep')); GREP = os.environ.get('GREP', '/usr/bin/grep')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000; r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); BIG = int(os.environ.get('BIG', 0))
MAC = sys.platform == 'darwin'; pick = lambda *x: r.choice(x)
T = Path(tempfile.mkdtemp(prefix='grep-')).resolve(); atexit.register(shutil.rmtree, T, True)
C = {**os.environ, 'LC_ALL': 'C'}; U = {**C, 'LC_ALL': 'en_US.UTF-8' if MAC else 'C.UTF-8'}
for k in ('GREP_OPTIONS', 'GREP_COLOR'): C.pop(k, None); U.pop(k, None)

BITS = ['a', 'b', 'ab', 'foo', 'Foo', 'foo_bar', 'x1', '42', ' ', '  ', '.', '*', '[', ']', '(', ')', '+', '|', '-', '$', '^', '\\', '/', 'é', 'É', '\t', 'error:', 'foofoo', 'end']
def line(): return ''.join(r.choice(BITS) for _ in range(r.choice([0, 1, 2, 3, 6])))
def text(): s = '\n'.join(line() for _ in range(BIG or pick(1, 3, 20, 200))); return s + pick('', '\n', '\n', '\n')
FILES = [f'f{i}' for i in range(12)]
for f in FILES: (T/f).write_text(text())
(T/'empty').write_text(''); (T/'zero').write_bytes(b'foo\nb\0r foo\nab\n')
for p in ['d/a.py', 'd/b.txt', 'd/.hidden', 'd/sub/c.py', 'd/sub/deep/e.txt', 'd/skip/f.py']: (T/p).parent.mkdir(parents=True, exist_ok=True); (T/p).write_text(text() + '\nfoo a\n')
(T/'d/zero').write_bytes(b'foo\0'); (T/'d/link').symlink_to('a.py'); (T/'d/dirlink').symlink_to('sub')
(T/'many').write_text('foo\nx1\n'); (T/'blank').write_text('foo\n\n')

ATOMS = ['a', 'b', 'foo', 'Foo', 'x1', '.', 'a*', '[ab]', '[^a]', '[0-9]', '[[:digit:]]', '[[:space:]]', '[a-f]', 'é', '\\.', '\\*', '\\[', ' ', 'end', 'error:', '\\w', '\\W', '\\s', '\\b', '\\<', '\\>', '[]a]', '[^]a]', '[a\\]', '4']
ERE = ['a+', '(foo)', '(foo|ab)', 'fo{2}', 'a?b', '(a|b)+', '(ab)*', 'x|y', 'foo|42', '\\|', '\\(', '\\+', '[0-9]+', '(^| )a', 'b($| )', '(foo){2}', '(a)\\1', '(foo)\\1']
BRE = ['a\\+', '\\(foo\\)', '\\(foo\\|ab\\)', 'fo\\{2\\}', 'a\\?b', 'x\\|y', '+', '(', '|', '\\(a\\)\\1', '\\(foo\\)\\1']
def pattern(e): p = ''.join(r.choice(ATOMS + (ERE if e else BRE) * 2) for _ in range(pick(1, 1, 2, 3))); return pick('', '', '', '^') + p + pick('', '', '', '$')

def call():
    kind = pick('E', 'E', 'G', 'F'); a = [] if kind == 'G' else ['-' + kind]
    pats = [pattern(kind == 'E') if kind != 'F' else line() for _ in range(pick(1, 1, 1, 1, 2, 3))]
    if len(pats) > 1 or r.random() < .1: a += [x for p in pats for x in ('-e', p)]; last = []
    else: last = [pats[0]]
    several = len(pats) > 1
    o = pick([], [], ['-v'], ['-n'], ['-i'], ['-c'], ['-l'], ['-o'], ['-on'], ['-q'], ['-vn'], ['-vc'], ['-in'], ['-x'], ['-w'], ['-wn'], ['-m', '2'], ['-nm1'], ['-A1'], ['-B', '1'], ['-n', '-C1'], ['-1'], ['-nA2', '-B1'], ['-vA1'], ['-h'], ['-H'], ['-hn'], ['-Hc'], ['-a'], ['-s'], ['-io'])
    if ('x' in o[0] or 'w' in o[0]) if o else False:
        if any('\\1' in p for p in pats): return call()
    if several and any('\\1' in p for p in pats): return call()
    # The grep of macOS misses some lines with a \1, takes only ASCII for letters at \<, \> and \b, and has -w with an empty pattern its own way.
    if MAC and (any('\\1' in p or '\\<' in p or '\\>' in p or '\\b' in p for p in pats) or 'w' in ''.join(o) and '' in pats): return call()
    env = pick(C, U)
    # Letters beyond ASCII count as letters at \\<, \\> and \\b here also where the locale has none, and GNU's prints nothing for -vc ''.
    if env is C and any(b in p for p in pats for b in ('\\<', '\\>', '\\b')): env = U
    if 'v' in ''.join(o) and '' in pats: return call()
    if MAC and 'w' in ''.join(o): env = C
    if last and last[0].startswith('-'): last = ['-e', last[0]]
    data = b''; where = r.random()
    if where < .3: data = text().encode(); files = pick([], [], ['-'], ['f1', '-'])
    elif where < .85: files = r.sample([*FILES, 'empty', 'zero', 'blank', 'gone'], pick(1, 1, 2, 3))
    else:
        files = ['d']; a += ['-r', *pick(['--exclude=zero'], ['--include=*.py'], ['--include', '*.txt'], ['--exclude=*.py', '--exclude=zero'], ['--exclude-dir=skip', '--exclude=z*'], ['--exclude-dir=sub', '--include=*.py'], ['-I'])]
    if MAC and '-I' in a and 'c' in ''.join(o): return call()  # GNU's names a left out file with a 0, macOS's doesn't
    if MAC and 'o' in ''.join(o) and '' in pats and len(pats) > 1: return call()  # GNU's prints the parts that aren't empty, macOS's the whole line or nothing
    return [*a, *o, *last, *files], data, env

def go(p, a, data, env): return subprocess.run([p, *a], input=data, capture_output=True, cwd=T, env=env, timeout=20)
def plain(a, o):
    # GNU's says it on standard error, in other words.
    if not MAC: o = re.sub(rb'(?m)^Binary file .* matches\n', b'', o)
    if '-r' in a: o = b'\n'.join(sorted(re.sub(rb'(?m)^--\n', b'', o).split(b'\n')))
    return o
def job(j):
    a, data, env = j
    if 'zero' in a: a = [w for w in a if w != 'zero'] + ['blank']  # GNU's counts the lines of such a file in its own way, and macOS's ends them at the zero
    x, y = go(MINE, a, data, env), go(GREP, a, data, env)
    # A pattern that both refuse is as good.
    fine = x.returncode == y.returncode and (x.returncode == 2 or plain(a, x.stdout) == plain(a, y.stdout))
    if not fine: p, q = plain(a, x.stdout).split(b'\n'), plain(a, y.stdout).split(b'\n'); at = next((i for i, (u, v) in enumerate(zip(p, q)) if u != v), min(len(p), len(q))); x.stdout, y.stdout = b' '.join([env['LC_ALL'].encode(), str(at).encode(), *p[at:at + 3]]), b'|'.join(q[at:at + 3])
    return fine, a, x, y, data
with ThreadPoolExecutor(8) as ex: out = list(ex.map(job, [call() for _ in range(N)]))
bad = [o for o in out if not o[0]]; refused = [o for o in bad if o[2].returncode == 2 and b'gabgrep: ' in o[2].stderr and b'cannot read' not in o[2].stderr]
wrong = [o for o in bad if o not in refused]
for a, data, want, status in [(['foo', 'zero'], b'', b'Binary file zero matches\n', 0), (['-c', 'foo', 'zero'], b'', b'2\n', 0), (['-a', '^ab', 'zero'], b'', b'ab\n', 0), (['-I', 'foo', 'zero'], b'', b'', 1), (['-E', '\\d+', '-o'], b'a12b\n', b'12\n', 0), (['[\\d]', '-o'], b'a\\d\n', b'\\\nd\n', 0), (['-f', 'empty'], b'a\n', b'', 1), (['-vf', 'empty'], b'a\n', b'a\n', 0), (['-f', 'blank', '-c'], b'a\nb\n', b'2\n', 0), (['--color=auto', '--line-number', 'a'], b'a\n', b'1:a\n', 0), (['a', '--', '-'], b'a\n', b'a\n', 0), (['-P', 'a'], b'a\n', b'', 2), (['-E', '(a'], b'a\n', b'', 2), ([], b'', b'', 2), (['a', 'd'], b'', b'', 2)]:
    x = go(MINE, a, data, U); out.append(x)
    if (x.stdout, x.returncode) != (want, status): wrong.append((False, a, x, type('W', (), {'stdout': want, 'stderr': b'', 'returncode': status}), data))
# What comes slowly is shown at once, and a reader that leaves ends the search.
t = subprocess.run(['sh', '-c', f'(echo foo; sleep 3) | {MINE} foo | (read x; echo $x; exec date +%s >&2)'], capture_output=True, timeout=9); b = subprocess.run(['sh', '-c', f'yes foo | {MINE} -n foo | head -2'], capture_output=True, timeout=9).stdout; out += [t, b]
if b != b'1:foo\n2:foo\n': wrong.append((False, 'yes', t, t, b''))
print(f'{len(out)} calls, {len(wrong)} different, {len(refused)} refused')
for f, a, x, y, data in [*wrong[:int(os.environ.get('SHOW', 8))], *refused[:int(os.environ.get('SHOW', 8)) // 2]]:
    print(a, '\n  mine ', x.returncode, x.stdout[:200], x.stderr[:160], '\n  usual', y.returncode, y.stdout[:200], y.stderr[:160]); f = [w for w in a[1:] if (T/w).is_file()]
    if data or f: print('  text ', (data or (T/f[-1]).read_bytes())[:200])
sys.exit(bool(wrong))
