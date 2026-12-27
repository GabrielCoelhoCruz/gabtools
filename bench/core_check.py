#!/usr/bin/env python3
"""Random calls of `core` beside the macOS tools: output and success have to be equal.

core prints as the macOS tools do. GNU's wc and uniq -c pad their numbers in another way, and its seq counts down only
with a step, so on Linux the blanks around numbers don't count and seq gets that step."""
import atexit, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
CORE = os.environ.get('CORE', str(Path(__file__).resolve().parent.parent/'bin/core')); N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
BIG = int(os.environ.get('BIG', 0))  # lines in every file: from about 60,000, core works in parallel
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(seed); ENV = {**os.environ, 'LC_ALL': 'C'}
def text():
    kind = 1 if BIG else r.randrange(5)
    if kind == 0: return r.choice(['', '\n', 'a', 'a\n', '\n\n', ' \n', 'a\n\nb'])
    word = lambda: r.choice(['a', 'b', 'B', 'ab', '', ' ', 'x y', '10', '9', '-3', '1.5', '1.50', '007', '-0', '0', '.5', '-.5', '1.', 'é', '\t', 'a:b:c', ':', '::', '12345678901234567890', 'abcdefgh', 'abcdefghi', '+4', '- 1', '1e3', '--2'])
    s = '\n'.join(word()+r.choice(['', ':', ' '])+word() if r.random() < .5 else word() for _ in range(BIG or r.choice([1, 3, 20, 3000])))
    return s+r.choice(['', '\n'])
def pick(*x): return r.choice(x)
MAC = sys.platform == 'darwin'
def plain(a, o): return o if MAC or a[0] != 'wc' and a[:2] != ['uniq', '-c'] else re.sub(rb'(?m)^ *((?:\d+ +)*\d+)(?= |$)', lambda m: b' '.join(m[1].split()), o)
def closed(d): return d if not d or d.endswith(b'\n') else d+b'\n'
def call(i):
    f, g = T/f'{i}a', T/f'{i}b'; f.write_text(text()); g.write_text(text()); r.random() < .1 and (f.rename(T/f'{i}real'), f.symlink_to(T/f'{i}real')); files = pick([f], [f], [f, g], []); n = str(pick(0, 1, 2, 5, 2999, 9999)) ; two = [str(x) for x in files]; one = two[:1]
    lst = pick('1', '2', '1,3', '2-', '-2', '2-3', '1-', '3,1', '1,1')
    t = r.randrange(13)
    if t == 0: a = ['cat', *two]; b = a
    elif t == 1: n = pick('1', '2', '5', '2999', '9999'); a = ['head', *pick(['-n', n], ['-'+n], ['-n'+n]), *two]; b = a
    elif t == 2: a = ['tail', *pick(['-n', n], ['-n', '+'+n], ['-n'+n]), *one]; b = a
    elif t == 3: a = ['wc', *pick([], ['-l'], ['-w'], ['-c'], ['-lc'], ['-wl']), *two]; b = a
    elif t in (4, 5): a = ['sort', *pick([], ['-r'], ['-n'], ['-u'], ['-nr'], ['-nu'], ['-ru'], ['-nru']), *two]; b = a
    elif t == 6: a = ['uniq', *pick([], ['-c'], ['-d'], ['-u']), *one]; b = a
    elif t == 7: a = ['cut', '-d', pick(':', ' '), '-f', lst, *two]; b = a
    elif t == 8: a = ['cut', '-c', lst, *two]; b = ['cut', '-b', lst, *two]
    elif t == 9: a = ['seq', *pick([n], ['3', n], ['-5', '2', '9'], ['10', '-3', '-4'])]; b = a if MAC or len(a) == 4 else ['seq', *(w := ['1', *a[1:]][-2:])[:1], *(['-1'] if int(w[1]) < int(w[0]) else []), w[1]]
    elif t == 10: a = ['sha256', *(two or ['-'])]; b = ['shasum', '-a', '256', *(two or ['-'])]
    elif t == 11: a = ['tac', *one]; b = ['tail', '-r', *one]
    else: p = pick('/', '//', 'a', 'a/', '/a', '/a/b.ts', 'a//b', './x', '..', 'a/b/', '//a', 'a//', '.ts'); a, b = pick((['basename', p],)*2, (['basename', p, '.ts'],)*2, (['dirname', p],)*2)
    data = text().encode() if not files else b''
    if a[0] in ('cut', 'uniq'):  # macOS leaves a last line open and joins the next file to it. core closes it, as GNU does.
        for x in files: x.write_bytes(closed(x.read_bytes()))
        data = closed(data)
    return a, b, data
def run(job):
    a, b, data = job; x = subprocess.run([CORE, *a], input=data, capture_output=True, env=ENV); y = subprocess.run(b, input=data, capture_output=True, env=ENV)
    # `tail -r` leaves a last line without a line end joined to the next one.
    same = plain(a, x.stdout) == plain(a, y.stdout) and (x.returncode == 0) == (y.returncode == 0)
    if a[0] == 'tac': src = Path(a[1]).read_bytes() if len(a) > 1 else data; same = x.stdout == b''.join(l+b'\n' for l in reversed(src.split(b'\n')[:-1] if src.endswith(b'\n') or not src else src.split(b'\n')))
    return same, a, x.stdout[:200], y.stdout[:200], x.stderr[:200], y.stderr[:200]
with ThreadPoolExecutor(6) as ex: out = list(ex.map(run, [call(i) for i in range(N)]))
# The end of a large file is read in pieces and searched in blocks. Those in /proc don't say how large they are.
F = T/'long'; F.write_text(''.join('x' * r.choice([0, 1, 5, 30, 31, 32, 33, 64, 200]) + '\n' for _ in range(20_000)) + r.choice(['', 'end']))
for q, ns in ((F, (0, 1, 2, 31, 32, 33, 1000, 2900, 19_999, 20_000, 99_999)), *(((Path('/proc/self/mountinfo'), (1, 3, 99_999)),) if os.path.exists('/proc/self/mountinfo') else ())):
    out += [run((['tail', '-n', str(k), str(q)],)*2+(b'',)) for k in ns]
bad = [o for o in out if not o[0]]; tools = {}
for o in out: tools.setdefault(o[1][0], [0, 0])[0] += 1; tools[o[1][0]][1] += not o[0]
print(f'{len(out)} calls, {len(bad)} different', {k: v for k, v in tools.items()})
for o in bad[:int(os.environ.get('SHOW', 8))]: print([str(x).replace(str(T), 'T') for x in o[1]], '\n  core ', o[2], o[4], '\n  usual', o[3], o[5])
sys.exit(bool(bad))
