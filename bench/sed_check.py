#!/usr/bin/env python3
"""Fixed and random sed scripts through `gabsed` and the usual sed: output and success have to be equal.

  sed_check.py [COUNT] [SEED]        SED=/path/to/sed picks another reference
  sed_check.py --record FILE [...]   only runs the reference and keeps what it says, for another machine
  sed_check.py --expect FILE [...]   compares with what was kept there

gabsed does as GNU sed has it. With the sed of macOS as reference, cases where the two are known to differ are left out:
an N on the last line, a last line without its end, and what POSIX leaves open or macOS lacks.
"""
import atexit, base64, json, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
args = sys.argv[1:]; mode = file = None
if args and args[0] in ('--record', '--expect'): mode, file = args[0], args[1]; args = args[2:]
N = int(args[0]) if args else 1500; seed = int(args[1]) if len(args) > 1 else 1
TOOL = os.environ.get('GABSED', str(Path(__file__).resolve().parent.parent/'bin/gabsed')); SED = os.environ.get('SED', 'sed')
GNU = mode == '--expect' or b'GNU' in subprocess.run([SED, '--version'], capture_output=True, stdin=subprocess.DEVNULL).stdout
T = Path(tempfile.mkdtemp()); atexit.register(shutil.rmtree, T, True); r = random.Random(seed)
def pick(*x): return r.choice(x)
WORDS = ['a', 'b', 'ab', 'abc', 'foo', 'bar', 'foobar', 'x=1', 'y=22', '10', '7', 'a,b,c', 'x y', '', ' ', 'aab', 'b/c', 'Foo', 'BAR', 'end', 'start', '-', 'a.b', '\\', 'é', 'ñandú', '\t']
def text(lines=None):
    n = lines or pick(0, 1, 2, 3, 5, 9, 30)
    s = '\n'.join(pick('', ' ', ',').join(r.choice(WORDS) for _ in range(pick(0, 1, 1, 2, 3, 5))) for _ in range(n))
    return s + ('\n' if n and (not GNU or r.random() < .8) else '')
BIG = [text(45_000), text(45_000)]
ATOMS = ['a', 'b', 'o', 'x', '[a-c]', '[^,]', '.', '[0-9]', '[[:alpha:]]', '[[:space:]]', 'foo', 'ab', ',', '=', 'é', '[éúñ]', '[]x]', '\\.', '\\/']
HARD = re.compile('[^\x00-\x7f]'); state = {'empty': False, 'labels': 0}
def regex(ere, top=True):
    out = ''; groups = 0; empty = True
    if r.random() < .15: out += '^'
    for _ in range(pick(1, 1, 2, 2, 3)):
        a = r.choice(ATOMS)
        if top and r.random() < .3:
            inner, _g = regex(ere, False); inner = inner.strip('^$')
            if inner:
                a = f'({inner})' if ere else f'\\({inner}\\)'; groups += 1
                if ere and r.random() < .4: a = f'({inner}|{r.choice(ATOMS)})'
        q = r.random(); empty = empty and (q < .25 or .32 <= q < .38 or 'é?' in a or '*' in a)
        if q < .25: a += '*'
        elif q < .32: a += '+' if ere else '\\{1,\\}'
        elif q < .38: a += '?' if ere else '\\{0,1\\}'
        elif q < .42: a += '{2}' if ere else '\\{2\\}'
        out += a
    if r.random() < .12: out += '$'
    state['empty'] |= empty
    return out, groups
def address(ere, last=True):
    k = r.random()
    if k < .3: return str(pick(1, 2, 3, 5, 100))
    if k < .4 and last: return '$'
    return f'/{regex(ere)[0]}/'
def command(ere, depth=0):
    a = ''
    if r.random() < .5:
        a = address(ere)
        # The sed of macOS misses a range by line numbers if its first line never gets there.
        if r.random() < .3 and (GNU or not a[0].isdigit()): a += ',' + address(ere)
        if r.random() < .15: a += '!'
    k = r.randrange(22); one = a if GNU or ',' not in a else '2'  # macOS gives some commands just one address
    if k < 9:
        p, g = regex(ere)
        # GNU's groups take the first choice of a | that fits. POSIX, macOS and gabsed take the longest.
        if GNU and '|' in p: g = 0
        to = ''.join(pick('X', '&', '-', 'yy', '\\&', *[f'\\{i+1}' for i in range(g)]) for _ in range(pick(0, 1, 1, 2, 3)))
        return f'{a}s/{p}/{to}/{pick("", "", "g", "g", "p", "2", "gp")}'
    if k == 9: return f'{a}y/abcé/xyzw/'
    if k == 10: return a + pick('p', 'd', 'p')
    if k == 11: return a + pick('h', 'H', 'g', 'G', 'x')
    if k == 12: return a + pick('h;G', 'x;p;x', 'H;x', 'G;h')
    if k == 13: return pick(a+'n', a+'P', one+'=', a+'n;d')
    if k == 14: return '$!N;P;D' if not GNU or r.random() < .5 else 'N;P;D'
    if k == 15: return pick((one or '2')+pick('a', 'i'), ((a if GNU else one.rstrip('!')) or '2')+'c') + '\\\n' + pick('text', 'two\\\nlines', 'x\\\\y')
    if k == 16 and depth < 2: return a + '{\n' + '\n'.join(command(ere, depth+1) for _ in range(pick(1, 2, 3))) + '\n}'
    if k == 17:
        state['labels'] += 1; n = state['labels']; return f':a{n}\ns/' + pick('aa', 'foo', '  ', ',,') + '/' + pick('a', '-', '') + f'/\nta{n}'
    if k == 18: return f'{address(ere)}b\ns/$/!/' if depth == 0 else 'p'
    if k == 19: return f'{pick("3", "/foo/", "$")}q'
    if k == 20: return '$!{h\nd\n}\nH\nx' if depth == 0 else 'd'
    return a + 'd'
def random_case(i):
    ere = r.random() < .4; quiet = r.random() < .25
    big = i % 12 == 0; state['empty'] = False
    while True:
        script = '\n'.join(command(ere) for _ in range(1 if big and r.random() < .6 else pick(1, 1, 2, 3)))
        # Together these can double the text with every line, and on many lines G and H alone make too much of it.
        if not ('D' in script and re.search('[HGx]', script)) and not (big and re.search('[HG]', script)): break
    if quiet: script += '\n' + pick('p', '/a/p', '$p', '2,4p' if GNU else '/b/,4p')
    data = [r.choice(BIG)] if big else [text() for _ in range(pick(1, 1, 1, 2))]
    if GNU and state['empty']: data = [HARD.sub('n', d) for d in data]  # GNU finds empty matches inside a character of several bytes
    return [*(['-n'] if quiet else []), *(['-E'] if ere else []), script], data, r.random() < .3 and len(data) == 1
THREE = '1\n2\n3\n'; WORD = 'hello world\nfoo bar\n\nlast one\n'
FIXED = [(a if isinstance(a, list) else [a], [d], False) for d in (THREE, WORD) for a in (
    'p', ['-n', 'p'], ['-n', '$='], 'G', '1!G;h;$!d', 'n;d', '$!N;$!D', '2q', '2,3d', '2,1p', '2,/2/d', '/2/,1d', '$d', 's/o/0/2', 's/o/0/g', 's/x*/-/g', 's/$/\\\n/',
    's/\\(.*\\) \\(.*\\)/\\2 \\1/', ['-E', 's/(.)(.)?/\\2\\1/g'], 's,/,|,g', 's|o|\\||', 'y/lo2/01x/', '1i\\\nhead', '$a\\\nend\\\n  more', '2c\\\nnew', '2,3c\\\nnew', '2!c\\\nx', '/^$/d', '/o/!d', '/o/{\ns//O/\np\n}',
    ['-n', '2{p;q;}'], ['-n', '/foo/,/last/p'], ['-n', '/foo/,$p'], '=', ['-n', 'l'], ['-e', 's/l/L/', '-e', 's/L/M/2'], 's/[/]/x/', 's/a\\{0,1\\}l/<&>/g', 's/[^ ]* *//;s/^/> /', '#n\np', '$!{h;d;};x;G', '1~', 's/a', 'k', 's/a/\\1/', '3,2!s/^/x/', '\\,o,s,o,0,', 's/\\n//', 'x;s/^/a/;x;G', 't\ns/l/L/;t\ns/$/no/', 's/\\(l\\)\\1/<\\1>/',
    ['-E', 's/^(.*)$/[\\1]/'], '/o/s/l/L/gp', 's/.\\{3\\}$/x/', '1,/o/s/^/-/', '2,3{\n2d\ns/^/=/\n}')]
MORE = [(a if isinstance(a, list) else [a], [d], False) for d in (THREE, WORD, '1\n2\n3', 'x') for a in (
    '1d;1,2p', '2d;2,3s/^/R/', ':a\n/one$/!{\nN\nba\n}\ns/\\n/,/g', ['-E', 's/(.)\\1/<\\1>/g'], 'N', 'N;s/\\n/,/', 'N;N;l;D', 'a foo', '2i\\  foo', '1i  hello', '2q5', '2Q', '2Q7', '1~2d', '0~2d', '2~0p', '2,+1d', '2,~2p', '1,~2d', '0,/1/d', '0,/o/s//0/', '/1/,+1d', 's/O/x/I', 's/O/x/Ig', '/HELLO/Id', 's/\\w\\+/X/g', 's/\\s/_/g', 's/\\bw/W/', 's/\\<./\\u&/g', 's/.*/\\U&/', 's/\\w\\+/\\L\\u&/g',
    's/\\(.\\)\\(.*\\)/\\U\\1\\E\\2/', 's/o\\|l/0/g', 's/lo\\?/X/g', 's/\\t/T/;s/ /\\t/', 's/\\x6c/L/g', 's/o/\\x4f/', 's/l/\\o101/', 'z;s/^$/e/', '2{F;=}', 's/^/a/M', 'N;s/^/>/Mg', 'N;s/$/</mg', 'N;s/\\`/>/Mg', ':a;N;$!ba;s/\\n/ /g', '2{b};s/$/x/', '/2/{s//X/;b};d', 'T;s/^/n/', 's/l/L/;T;s/^/y/', ['-s', '-n', '$p'], ['-z', 's/\\n/,/g'], ['-l', '5', '-n', 'l'],
    ['-n', 'l 9'], ['-E', 's/(a|l+)o/<\\1>/'], ['-E', 's/\\w+$/[&]/'], ['-n', '2{p}'], '$!{$!N;}', 'y/l\\n/\\n\\\\/', 'a\\ttab', '2r /nonexistent', '1!{2!d}', 's/a\\|\\(l\\)/<\\1>/g', 's/\\W/./2g', 's/l/x/2p', ['--expression=p', '-n'], ['-ne', '2p'], 's/[\\n]/x/;s/[\\t ]/T/', 'D', 'n;n;s/./x/', '$!n;s/^/x/', '2,3!{s/^/q/}', '5,1p;1,1d', "s/\\'/E/", '2{', '}', 'p p', 'y/ab/c/', 's/a/b/gg', 's/a/b/0', '0p', ':', 'bnowhere')]
if GNU:
    FIXED += MORE; FIXED += [([p], [WORD, THREE], False) for p in ('$d', '1d', '$!N;s/\\n/+/', '4,5d', '=')] + [(['-s', p], [WORD, THREE], False) for p in ('$d', '1d', '1F', 'N;N;s/\\n/+/g')]
CASES = FIXED + [random_case(i) for i in range(N)]
ENV = {**os.environ, 'LC_ALL': 'C.UTF-8'}
def call(tool, i):
    a, data, piped = CASES[i]; names = []
    if not piped:
        for k, d in enumerate(data): names.append(f'{i}_{k}'); (T/names[-1]).write_text(d)
    try: p = subprocess.run([tool, *a, *names], input=data[0].encode() if piped else b'', capture_output=True, env=ENV, cwd=T, timeout=8)
    except subprocess.TimeoutExpired: return b'timeout', 0, b''
    finally:
        for n in names: (T/n).unlink()
    return p.stdout, 1 if p.returncode == 4 or p.returncode and not GNU else p.returncode, p.stderr
def ask(tool):
    with ThreadPoolExecutor(6) as ex: return list(ex.map(lambda i: call(tool, i), range(len(CASES))))
import hashlib
def short(o): return o if len(o) < 2000 else b'#' + hashlib.sha256(o).hexdigest().encode()
if mode == '--record':
    Path(file).write_text(json.dumps([[base64.b64encode(short(o)).decode(), c] for o, c, _ in ask(SED)])); sys.exit(0)
usual = [(base64.b64decode(o), c, b'') for o, c in json.loads(Path(file).read_text())] if mode else [(short(o), c, e) for o, c, e in ask(SED)]
mine = ask(TOOL); bad = [i for i in range(len(CASES)) if usual[i][0] != b'timeout' and (short(mine[i][0]), mine[i][1]) != usual[i][:2]]
# -i: the lines go into the file, and what w /dev/stdout prints doesn't.
place = []
for script, text, kept, said in (('w /dev/stdout', 'a\nc', 'a\nc', 'a\nc'), *((s, 'a\nc\n', k, o) for s, k, o in (('1w /dev/stdout', 'a\nc\n', 'a\n'), ('s/a/b/w /dev/stdout', 'b\nc\n', 'b\n'), ('w /dev/stdout', 'a\nc\n', 'a\nc\n')))):
    (T/'place').write_text(text); p = subprocess.run([TOOL, '-i', script, 'place'], capture_output=True, text=True, env=ENV, cwd=T)
    if ((T/'place').read_text(), p.stdout, p.returncode) != (kept, said, 0): place.append(script); print('-i', script, repr((T/'place').read_text()), repr(p.stdout), p.returncode)
# -z and -s as GNU sed has them, which macOS doesn't know. The files are a, first\n, and b, second\n.
(T/'a').write_text('first\n'); (T/'b').write_text('second\n')
for args, given, said in ((['-zn', '='], b'x\0y\n\0', b'1\0002\0'), (['-zn', 'l'], b'x\0y\n\0', b'x$\0y\\n$\0'), (['-zn', 'l 3'], b'xyz\0', b'xy\\\0z$\0'), (['-z', 'i hello'], b'x\0', b'hello\0x\0'), (['-z', 'i\\\ntwo\\\nlines'], b'x\0', b'two\nlines\0x\0'),
        (['-z', 'c hello'], b'x\0', b'hello\0'), (['-z', 'a hello'], b'x\0', b'x\0hello\n'), (['-sn', '1{x;p;}', 'a', '-'], b'second\n', b'\n\n'), (['-sn', '1{x;p;x;h;}', 'a', 'b'], b'', b'\n\n'), (['-sn', '$p', 'a', '-', 'b'], b'q\nr\n', b'first\nr\nsecond\n'),
        (['-s', '1d', '-', 'a'], b'q\nr\n', b'r\n'), (['-sn', '$=', '-', 'a'], b'q\nr\n', b'2\n1\n')):
    p = subprocess.run([TOOL, *args], input=given, capture_output=True, env=ENV, cwd=T)
    if (p.stdout, p.returncode) != (said, 0): place.append(args); print(args, p.stdout, p.returncode, p.stderr[:200])
for script in ('1q', '1{p;q;}', '2{x;p;q;}'):  # Input without an end: only what is needed gets read.
    yes = subprocess.Popen(['yes'], stdout=subprocess.PIPE); p = subprocess.Popen([TOOL, '-s', script, '-'], stdin=yes.stdout, stdout=subprocess.PIPE); yes.stdout.close()
    try: p.communicate(timeout=8)
    except subprocess.TimeoutExpired: p.kill(); place.append(script); print('-s', script, 'reads on without an end')
    yes.kill(); yes.wait()
print(f'{len(CASES)} calls ({sum(len(c[1][0]) > 262_144 for c in CASES)} on large input), {sum(u[0] == b"timeout" for u in usual)} without an end, {len(bad)} different, reference {"GNU" if GNU else "macOS"} sed')
for i in bad[:int(os.environ.get('SHOW', 8))]: print(CASES[i][0], [d[:120] for d in CASES[i][1]], '\n  gabsed', mine[i][0][:200], mine[i][1:], '\n  usual ', usual[i][0][:200], usual[i][1:])
sys.exit(bool(bad or place))
