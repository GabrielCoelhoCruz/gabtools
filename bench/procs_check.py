#!/usr/bin/env python3
"""Checks `procs` against `ps` and `lsof` on macOS, and against its own reading of /proc on Linux.

It starts programs with known memory, processor time and ports, and looks for them."""
import os, re, socket, subprocess, sys, time
from pathlib import Path

PROCS = os.environ.get('PROCS') or str(Path(__file__).resolve().parent.parent/'bin/procs')
MAC = sys.platform == 'darwin'
bad, n = [], 0


def check(ok, *what):
    global n
    n += 1
    if not ok: bad.append(what)


def ask(*a): return subprocess.run([PROCS, *a], capture_output=True, text=True)


def seconds(t):
    m = re.fullmatch(r'(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?', t); h, mi, s = (int(x or 0) for x in m.groups()); return h * 3600 + mi * 60 + s


def processes():
    """pid: (memory in MB, seconds, path, name) as the system tells it."""
    out = {}
    if MAC:
        for l in subprocess.run(['ps', '-xo', 'pid=,rss=,time=,comm='], capture_output=True, text=True).stdout.splitlines():
            pid, rss, t, comm = l.split(None, 3); m, s = t.rsplit(':', 1); out[int(pid)] = (int(rss) * 1024 / 1e6, sum(int(x) * 60 ** (i + 1) for i, x in enumerate(reversed(m.split(':')))) + float(s), comm, comm.rsplit('/', 1)[-1])
        return out
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try: d = (p/'stat').read_text(errors='replace')
        except OSError: continue
        name, rest = d[d.index('(') + 1:d.rindex(')')], d[d.rindex(')') + 2:].split()
        # A thread of the kernel, such as `ksoftirqd/0`, has only its name.
        try: path = os.readlink(p/'exe').removesuffix(' (deleted)'); name = path.rsplit('/', 1)[-1]
        except OSError:
            path = name
            if len(name) == 15:  # Cut short; the words it was started with may go on.
                try: w = (p/'cmdline').read_text(errors='replace').split('\0')[0]
                except OSError: w = ''
                if w.rsplit('/', 1)[-1].startswith(name): path = w; name = w.rsplit('/', 1)[-1]
        out[int(p.name)] = (int(rest[21]) * 4096 / 1e6, (int(rest[11]) + int(rest[12])) / 100, path, name)
    return out


hog = subprocess.Popen([sys.executable, '-c', 'import time\nb = bytearray(300_000_000)\nfor i in range(0, len(b), 4096): b[i] = 1\nprint(1, flush=True); time.sleep(60)'], stdout=subprocess.PIPE)
burn = subprocess.Popen([sys.executable, '-c', 'import time\nwhile time.process_time() < 2: pass\nprint(1, flush=True); time.sleep(60)'], stdout=subprocess.PIPE)
hog.stdout.readline(); burn.stdout.readline()
try:
    # Each process on its own.
    word = Path(processes()[hog.pid][2]).name; p = ask('-n', '0', word); rows = {int(m[1]): (int(m[2]), seconds(m[3]), m[4]) for m in re.finditer(r'^ *(\d+) +(\d+) MB +(\S+)  (.*)$', p.stdout, re.M)}
    held = processes()[hog.pid][0]
    # A Mac short of memory packs some of it away meanwhile.
    check(p.returncode == 0 and (MAC or held > 295) and abs(rows.get(hog.pid, (0,))[0] - held) <= held * (.3 if MAC else .02) + 1, 'the one with 300 MB', rows.get(hog.pid), held); check(rows.get(burn.pid, (0, 0))[1] in (1, 2, 3), 'the one that worked 2 s', rows.get(burn.pid))
    ref = processes()
    for pid in (hog.pid, burn.pid): check(pid in rows and rows[pid][2] == ref[pid][2], 'path', rows.get(pid), ref[pid])
    big = [int(x) for x in re.findall(r'^ *\d+ +(\d+) MB', ask('-n', '0', word).stdout, re.M)]; check(big == sorted(big, reverse=True), 'sorted by memory')
    def sums(ps):
        out = {}
        for mb, s, _, k in ps.values(): o = out.setdefault(k, [0, 0, 0]); o[0] += mb; o[1] += s; o[2] += 1
        return out
    # All of them, by name. Between two looks some come, go and grow, so the time before and after has to hold the answer.
    # A process that lives only for the moment in between is in neither, so look again on a wrong count. On a busy
    # machine a program that starts others all the time still shows a copy of itself too many. Too few is always wrong.
    for _ in range(6):
        a = processes(); p = ask('-n', '0'); b = processes(); names = {m[4]: (int(m[1]), seconds(m[2]), int(m[3])) for m in re.finditer(r'^ *(\d+) MB +(\S+) +(\d+)  (.*)$', p.stdout, re.M)}
        x, y = sums(a), sums(b); steady = [k for k in x if k in y and x[k][2] == y[k][2] and all(q in b for q in a if a[q][3] == k)]
        if MAC or all(names.get(k, (0, 0, x[k][2]))[2] == x[k][2] for k in steady): break
    for k in steady:
        # ps cuts nothing on macOS, but some names there are titles that a program gave itself.
        if k not in names:
            if not MAC and len(k) < 15: check(False, 'missing', k, x[k])
            continue
        mb, s, c = names[k]; check(x[k][2] <= c <= x[k][2] + 4 or MAC, 'count', k, names[k], x[k]); lo, hi = sorted([x[k][0], y[k][0]])
        if c == x[k][2]: check(lo * .8 - 5 <= mb <= hi * 1.2 + 5, 'memory', k, names[k], x[k], y[k]); check(x[k][1] - 62 <= s <= y[k][1] + 2, 'time', k, names[k], x[k], y[k])
    check(len(steady) > 5 or not MAC, 'too few names to compare', len(steady)); check(p.returncode == 0, 'status')
    t = [seconds(m) for m in re.findall(r'^ *\d+ MB +(\S+) ', ask('-c', '-n', '0').stdout, re.M)]; check(all(q + 61 >= w for q, w in zip(t, t[1:])), 'sorted by time')
    check('more names)' in ask('-n', '1').stdout, 'says what it left out')
    # One process by its number, with its command line.
    odd = subprocess.Popen(['sleep', '30.5']); p = ask(str(odd.pid)); check(p.returncode == 0 and re.search(rf'^ *{odd.pid} .*  sleep 30\.5$', p.stdout, re.M) and len(p.stdout.splitlines()) == 2, 'a process by number', p.stdout); odd.kill(); odd.wait()
    def told(pid): return subprocess.run(['ps', '-ww', '-o', 'command=', '-p', str(pid)], capture_output=True, text=True).stdout.rstrip('\n')
    mine = [q for q, v in processes().items() if q > 1][:300]
    for q in mine[::10]:
        x = told(q); p = ask(str(q)); y = told(q)
        # ps shows other marks for signs outside ASCII. One that is hidden shows its path alone.
        if x and x == y and x.isascii() and len(x) < 900 and not x.startswith('[') and x.count('  ') == 0: check(p.stdout.splitlines()[-1:] and p.stdout.splitlines()[-1].rstrip().endswith(x.rstrip()), 'command line', q, x, p.stdout)
    # Parents, in every view that has single processes.
    def parent(pid): return int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(pid)], capture_output=True, text=True).stdout or -1)
    kid = subprocess.Popen(['sleep', '31.25'])
    for a in ([str(kid.pid)], ['sleep'], ['-f', r'^sleep 31\.25$']):
        p = ask('-p', '-n', '0', *a); m = re.search(rf'^ *{kid.pid} +(\d+) +\d+ MB ', p.stdout, re.M); check(p.returncode == 0 and '   PPID ' in p.stdout.splitlines()[0] and m and int(m[1]) == os.getpid() == parent(kid.pid), 'parent', a, p.stdout)
        check('PPID' not in ask(*a).stdout, 'parents without -p', a)
    for q in mine[::25]:
        x = parent(q); p = ask('--ppid', str(q)); y = parent(q)
        if x == y and x >= 0: check(re.search(rf'^ *{q} +{x} ', p.stdout, re.M), 'parent of', q, x, p.stdout)
    # Patterns, beside pgrep.
    def found(*a): p = ask('-n', '0', *a); return p.returncode, {int(x) for x in re.findall(r'^ *(\d+) +\d+ MB', p.stdout, re.M)}
    def pgrep(*a): return {int(x) for x in subprocess.run(['pgrep', *a], capture_output=True, text=True).stdout.split()}
    tag = f'procs-check-{os.getpid()}'; odd = [subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)', *w]) for w in ([tag, 'one'], [tag, 'two'], [tag + 'x'])]
    try:
        for _ in range(50):  # Until each of them runs its own program.
            if all(tag in told(o.pid) for o in odd): break
            time.sleep(.1)
        pids = [o.pid for o in odd]
        for pat, want in ((tag, pids), (tag + ' (one|two)$', pids[:2]), (tag + '.$', pids[2:]), (f'sleep.60. {tag} t', pids[1:2])):
            check(found('-f', pat) == (0, set(want)) == found('--find', pat), 'pattern', pat, found('-f', pat), want); check(pgrep('-f', pat) == set(want), 'pgrep disagrees', pat, pgrep('-f', pat), want)
        p = ask('-q', '-f', tag); check(p.returncode == 0 and p.stdout == p.stderr == '', 'quiet', p.stdout); p = ask('-q', '-f', tag + 'none'); check(p.returncode == 1 and p.stdout == p.stderr == '', 'quiet, none'); p = ask('-f', tag + 'none'); check(p.returncode == 1 and p.stdout == '', 'a pattern that nothing has', p.stdout)
        # All of the name or all of the command line.
        check(kid.pid in found('-x', '-f', 'sleep')[1], 'all of a name'); check(found('-x', '-f', r'sleep 31\.25') == (0, {kid.pid}), 'all of a command line'); check(found('-x', '-f', r'leep 31\.25')[0] == 1 and found('-f', r'leep 31\.25') == (0, {kid.pid}), 'a part of one'); check(found('-x', '-f', tag)[0] == 1, 'the tag alone')
        # It never finds itself. A shell that starts it has the pattern in its own words, unless it is left out.
        sh = lambda a: subprocess.run(['sh', '-c', f'"{PROCS}" -n 0 {a} -f {tag}zzz; exit $?'], capture_output=True, text=True); p = sh(''); check(p.returncode == 0 and len(p.stdout.splitlines()) == 2 and ' sh -c ' in p.stdout, 'the shell itself', p.stdout)
        for a in ('-A', '--exclude-ancestors'): p = sh(a); check(p.returncode == 1 and p.stdout == '', 'without ancestors', a, p.stdout)
        check(found('-A', '-f', tag) == (0, set(pids)), 'others stay'); me = Path(__file__).name; check(os.getpid() in found('-f', re.escape(me))[1] and os.getpid() not in found('-A', '-f', re.escape(me))[1], 'this script is an ancestor')
        p = ask('-n', '1', '-f', tag); check('(2 more)' in p.stdout, 'says what it left out', p.stdout)
    finally: [o.kill() for o in odd]; [o.wait() for o in odd]; kid.kill(); kid.wait()
    for a in (['-f', '('], ['-f', 'a', 'b'], ['-q'], ['-x', 'a'], ['-A'], ['-p'], ['-p', ':'], ['-f']): p = ask(*a); check(p.returncode == 2 and p.stdout == '' and p.stderr, 'a mistake', a, p.returncode, p.stdout)
    # Ports.
    socks = []
    for fam, host in [(socket.AF_INET, '127.0.0.1'), (socket.AF_INET, '0.0.0.0'), (socket.AF_INET6, '::1'), (socket.AF_INET6, '::')]:
        try: s = socket.socket(fam); s.bind((host, 0)); s.listen()
        except OSError: continue
        socks.append((s, s.getsockname()[1], host in ('0.0.0.0', '::')))
    quiet = socket.socket(); quiet.bind(('127.0.0.1', 0)); port = socks[0][1]
    talk = [socket.create_connection(('127.0.0.1', port)) for _ in range(50)]
    every = ask(':').stdout
    for s, q, far in socks:
        p = ask(f':{q}'); want = 'other machines' if far else 'this Mac' if MAC else 'this machine'
        check(p.returncode == 0 and re.search(rf'^ *{q} +{os.getpid()}  {want} ', p.stdout, re.M) and len(p.stdout.splitlines()) == 2 and str(Path(__file__).name) in p.stdout, 'port', q, want, p.stdout); check(re.search(rf'^ *{q} +{os.getpid()} ', every, re.M), 'missing in :', q)
    check(ask(f':{quiet.getsockname()[1]}').returncode == 1, 'a port nobody listens on'); check(ask(f':{talk[0].getsockname()[1]}').returncode == 1, 'the near end of a connection')
    # A child that shares the socket is listed too, and one port on both kinds is one line.
    kid = subprocess.Popen(['sleep', '30'], pass_fds=[socks[0][0].fileno()]); time.sleep(.2); p = ask(f':{port}'); check(f' {kid.pid} ' in p.stdout and len(p.stdout.splitlines()) == 3, 'a shared socket', p.stdout); kid.kill(); kid.wait()
    two = socket.socket(); two.bind(('127.0.0.1', 0)); two.listen(); six = socket.socket(socket.AF_INET6)
    try: six.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1); six.bind(('::1', two.getsockname()[1])); six.listen(); check(len(ask(f':{two.getsockname()[1]}').stdout.splitlines()) == 2, 'both kinds are one line')
    except OSError: pass
    def listening():
        if MAC: return {(int(m[2]), int(m[1])) for m in re.finditer(r'^\S+ +(\d+) .*:(\d+) \(LISTEN\)', subprocess.run(['lsof', '-nP', '-a', '-u', str(os.getuid()), '-iTCP', '-sTCP:LISTEN'], capture_output=True, text=True).stdout, re.M)}
        inodes, out = {}, set()
        for f in ('/proc/net/tcp', '/proc/net/tcp6'):
            for l in open(f).read().splitlines()[1:]: w = l.split(); w[3] == '0A' and inodes.setdefault(f'socket:[{w[9]}]', int(w[1].rsplit(':', 1)[1], 16))
        free = set(inodes)
        for q in Path('/proc').glob('[0-9]*/fd/*'):
            try: l = os.readlink(q)
            except OSError: continue
            if l in inodes: out.add((inodes[l], int(q.parts[2]))); free.discard(l)
        return out | {(inodes[l], 0) for l in free}
    # Others open and close ports meanwhile: what was there before and after has to be listed, and nothing that never was.
    for _ in range(6):
        a = listening(); listed = {(int(q), int(w.replace('?', '0'))) for q, w in re.findall(r'^ *(\d+) +(\d+|\?)  ', ask(':').stdout, re.M)}; b = listening()
        if a & b <= listed <= a | b: break
    check(a & b <= listed <= a | b, 'all ports', (a & b) - listed, listed - (a | b))
    # Mistakes.
    for a in (':0', ':x', ':70000'): check(ask(a).returncode == 2, a)
    check(ask('no-such-program-at-all').returncode == 1, 'an unknown name'); check(ask('a', 'b').returncode == 2, 'two words'); check(ask('--nope').returncode not in (0, 101), 'an unknown option')
finally: hog.kill(); burn.kill()
print(f'{n} checks, {len(bad)} wrong')
for b in bad[:15]: print('  ', *(str(x)[:300] for x in b))
sys.exit(bool(bad))
