#!/usr/bin/env python3
"""Checks `procs` against `ps` and `lsof` on macOS, and against its own reading of /proc on Linux.

It starts programs with known memory, processor time and ports, and looks for them. It sends signals only to `sleep`s
of its own. The uptime, the load and the memory are compared with what the system's own tools say."""
import os, re, signal, socket, subprocess, sys, time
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
    word = Path(processes()[hog.pid][2]).name; p = ask('-n', '0', word); rows = {int(m[1]): (int(m[2]), seconds(m[3]), m[4]) for m in re.finditer(r'^ *(\d+) +(\d+) MB +(\S+) +\S+  (.*)$', p.stdout, re.M)}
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
        # ps shows other marks for signs outside ASCII, and on macOS `\012` for a new line. One that is hidden shows its path alone.
        if x and x == y and x.isascii() and '\\012' not in x and len(x) < 900 and not x.startswith('[') and x.count('  ') == 0: check(p.stdout.splitlines()[-1:] and p.stdout.splitlines()[-1].rstrip().endswith(x.rstrip()), 'command line', q, x, p.stdout)
    # Parents, in every view that has single processes.
    def parent(pid): return int(subprocess.run(['ps', '-o', 'ppid=', '-p', str(pid)], capture_output=True, text=True).stdout or -1)
    kid = subprocess.Popen(['sleep', '31.25'])
    for a in ([str(kid.pid)], ['sleep'], ['-f', r'^sleep 31\.25$']):
        p = ask('-p', '-n', '0', *a); m = re.search(rf'^ *{kid.pid} +(\d+) +\d+ MB ', p.stdout, re.M); check(p.returncode == 0 and '   PPID ' in p.stdout.splitlines()[0] and m and int(m[1]) == os.getpid() == parent(kid.pid), 'parent', a, p.stdout)
        check('PPID' not in ask(*a).stdout, 'parents without -p', a)
    for q in mine[::25]:
        x = parent(q); p = ask('--ppid', str(q)); y = parent(q)
        if x == y and x >= 0: check(re.search(rf'^ *{q} +{x} ', p.stdout, re.M), 'parent of', q, x, p.stdout)
    # How long each has been running, beside ps.
    def ran(pid):
        t = subprocess.run(['ps', '-o', 'etime=', '-p', str(pid)], capture_output=True, text=True).stdout.strip()
        if not t: return None
        d, _, r = t.rpartition('-'); return int(d or 0) * 86400 + sum(int(x) * 60 ** i for i, x in enumerate(reversed(r.split(':'))))
    def shown(t): d, _, r = t.rpartition('d'); return int(d or 0) * 86400 + seconds(r)
    for q in mine[::20] + [hog.pid, burn.pid, kid.pid]:
        x = ran(q); p = ask(str(q)); y = ran(q); m = re.search(rf'^ *{q} +\d+ MB +\S+ +(\S+)  ', p.stdout, re.M)
        if x is None or y is None: continue
        # The text leaves out the seconds behind hours and the minutes behind days.
        check(m and x - (3601 if x >= 86400 else 61 if x >= 3600 else 1) <= shown(m[1]) <= y + 1, 'running for', q, x, y, p.stdout)
    # Only the numbers, for scripts.
    def only(*a): p = ask('-t', *a); return p.returncode, [int(x) for x in p.stdout.splitlines()]
    check(only(str(kid.pid)) == (0, [kid.pid]) == only('-f', r'^sleep 31\.25$') == only('-x', '-f', r'sleep 31\.25'), 'only the number'); check(only('-f', 'no-such-words-at-all-[x]') == (1, []) == only('no-such-program-at-all'), 'no numbers')
    got = only('sleep')[1]; check(kid.pid in got and got == sorted(set(got)), 'the numbers of a name', got)
    for a in ([], [':'], ['-n', '3', 'sleep'], ['-c', 'sleep'], ['-p', 'sleep'], ['-q', '-f', 'x'], ['--uptime'], ['--mem']): p = ask('-t', *a); check(p.returncode == 2 and p.stdout == '' and p.stderr, 'a mistake with -t', a, p)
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
    # Signals. Only programs started right here ever get one. Everything else is a dry run.
    def gone(p):
        try: return p.wait(5)
        except subprocess.TimeoutExpired: return None
    def sent(p): return {(m[1], int(m[2])) for m in re.finditer(r'^sent (\S+) to (\d+)  sleep ', p.stdout, re.M)}
    long = f'6{os.getpid()}'; only = rf'^sleep {long}\.[0-9]+$'; kids = []
    # Run in the background, this script may have been told to ignore some of the signals, and its programs with it.
    def heed(): [signal.signal(s, signal.SIG_DFL) for s in (signal.SIGINT, signal.SIGQUIT, signal.SIGHUP)]
    def start(tail):
        k = subprocess.Popen(['sleep', f'{long}.{tail}'], preexec_fn=heed); kids.append(k)
        for _ in range(100):  # Until it runs its own program.
            if told(k.pid) == f'sleep {long}.{tail}': break
            time.sleep(.05)
        return k
    try:
        a, b, c = start(1), start(2), start(3)
        for w in (['-f', only, '-k', '--dry-run'], ['-k', '--dry-run', *(str(k.pid) for k in (a, b, c))]):
            p = ask(*w); check(p.returncode == 0 and {int(x) for x in re.findall(r'^would send TERM to (\d+)  sleep ', p.stdout, re.M)} == {a.pid, b.pid, c.pid} and len(p.stdout.splitlines()) == 3, 'dry run', w, p.stdout, p.stderr)
        p = ask('-q', '-f', only, '-k', '--dry-run'); check(p.returncode == 0 and p.stdout == p.stderr == '', 'quiet dry run', p.stdout)
        time.sleep(.2); check(all(k.poll() is None for k in (a, b, c)), 'a dry run ended something')
        # By number, then by pattern. Each signal ends `sleep` with its own number.
        p = ask('-k', str(a.pid)); check(p.returncode == 0 and sent(p) == {('TERM', a.pid)} and gone(a) == -signal.SIGTERM, 'by number', p.stdout, p.stderr); check(b.poll() is None and c.poll() is None, 'others stay')
        p = ask('-k', str(a.pid), str(b.pid)); check(p.returncode == 1 and sent(p) == {('TERM', b.pid)} and f'{a.pid}: no such process' in p.stderr and gone(b) == -signal.SIGTERM, 'one of two is gone', p.stdout, p.stderr)
        p = ask('-k', '--dry-run', str(a.pid)); check(p.returncode == 1 and p.stdout == '' and 'no such process' in p.stderr, 'dry run on nothing', p.stdout, p.stderr)
        p = ask('-x', '-f', rf'sleep {long}\.3', '-k', '-s', 'sigkill'); check(p.returncode == 0 and sent(p) == {('KILL', c.pid)} and gone(c) == -signal.SIGKILL, 'by pattern', p.stdout, p.stderr)
        p = ask('-f', only, '-k'); check(p.returncode == 1 and p.stdout == '', 'nothing left to signal', p.stdout)
        for i, (w, s) in enumerate([('INT', 'SIGINT'), ('hup', 'SIGHUP'), ('SIGQUIT', 'SIGQUIT'), ('usr1', 'SIGUSR1'), ('SigUsr2', 'SIGUSR2'), ('9', 'SIGKILL'), (str(int(signal.SIGUSR1)), 'SIGUSR1')]):
            k = start(10 + i); p = ask('-k', '--signal', w, str(k.pid)); check(p.returncode == 0 and sent(p) == {(s[3:], k.pid)} and gone(k) == -getattr(signal, s), 'signal', w, p.stdout, p.stderr, k.returncode)
        k = start(30); p = ask('-k', '-s', 'STOP', str(k.pid)); _, how = os.waitpid(k.pid, os.WUNTRACED); check(p.returncode == 0 and os.WIFSTOPPED(how) and os.WSTOPSIG(how) == signal.SIGSTOP, 'STOP', p.stdout)
        p = ask('-k', '-s', 'CONT', str(k.pid)); _, how = os.waitpid(k.pid, os.WCONTINUED); check(p.returncode == 0 and os.WIFCONTINUED(how), 'CONT', p.stdout)
        p = ask('-q', '-f', only, '-k'); check(p.returncode == 0 and p.stdout == p.stderr == '' and gone(k) == -signal.SIGTERM, 'quiet', p.stdout, p.stderr)
        # What started procs is spared without being asked, and so is procs itself.
        p = ask('-f', re.escape(me), '-k', '--dry-run'); check(str(os.getpid()) not in re.findall(r' to (\d+) ', p.stdout), 'this script would be signaled', p.stdout)
        p = subprocess.run(['sh', '-c', f'"{PROCS}" -f {tag}zzz -k --dry-run; exit $?'], capture_output=True, text=True); check(p.returncode == 1 and p.stdout == p.stderr == '', 'the shell itself would be signaled', p.stdout)
        # Of root there is always a process, and nobody else may signal it.
        if os.getuid():
            root = next(int(q) for q, u in (l.split() for l in subprocess.run(['ps', '-axo', 'pid=,uid='], capture_output=True, text=True).stdout.splitlines()) if u == '0' and int(q) > 1)
            p = ask('-k', '--dry-run', str(root)); check(p.returncode == 1 and p.stdout == '' and f'{root}: not allowed' in p.stderr, 'a process of root', root, p.stdout, p.stderr)
        # A mistake anywhere stops all of it before a signal goes out.
        k = start(40); one = str(k.pid)
        for w in (['0'], ['1'], ['--', '-1'], ['--', f'-{one}'], [f'-{one}'], ['x'], ['4294967297'], ['-s', 'NOPE'], ['-s', '0'], ['-s', '65'], ['-s', 'SIG'], ['-n', '1'], ['-p'], ['-c'], ['-t'], ['-q'], ['-x'], ['-A'], ['-f', only], ['--uptime'], ['--mem']): p = ask('-k', one, *w); check(p.returncode == 2 and p.stdout == '' and p.stderr, 'a mistake with -k', w, p.returncode, p.stdout)
        for w in (['-k'], ['-k', '-f', ''], ['-k', '-f', 'x*'], ['-k', '-f', 'zz|'], ['-k', '-f', '('], ['-s', 'TERM', one], ['--dry-run', one]): p = ask(*w, *([] if '--dry-run' in w or '-k' not in w else ['--dry-run'])); check(p.returncode == 2 and p.stdout == '' and p.stderr, 'a mistake about -k', w, p.returncode, p.stdout)
        time.sleep(.2); check(k.poll() is None, 'a mistake sent a signal')
    finally: [k.kill() for k in kids if k.returncode is None]; [k.wait() for k in kids]
    # The machine as a whole. Its numbers move meanwhile, so those before and after hold the answer.
    def up(): return time.time() - int(re.search(r'sec = (\d+)', subprocess.run(['sysctl', '-n', 'kern.boottime'], capture_output=True, text=True).stdout)[1]) if MAC else float(Path('/proc/uptime').read_text().split()[0])
    def count(): return len(subprocess.run(['ps', '-axo', 'pid='], capture_output=True, text=True).stdout.splitlines())
    x, load, many = up(), os.getloadavg(), count(); p = ask('--uptime'); y, load2, many2 = up(), os.getloadavg(), count()
    m = re.fullmatch(r'UPTIME     (?:(\d+)d )?(?:(\d+)h )?(\d+)m\nLOAD       (\d+\.\d\d)  (\d+\.\d\d)  (\d+\.\d\d)  \(1, 5 and 15 minutes\)\nPROCESSES  (\d+), (\d+)(?:( of yours) running| running threads?)\n', p.stdout); check(p.returncode == 0 and m and bool(m[9]) == MAC, 'uptime', p.stdout, p.stderr)
    if m:
        got = int(m[1] or 0) * 1440 + int(m[2] or 0) * 60 + int(m[3]); check(int(x // 60) <= got <= int(y // 60), 'how long it is up', got, x, y)
        # The system works its loads out anew every 5 s.
        for i in range(3): lo, hi = sorted((load[i], load2[i])); check(lo - .011 <= float(m[4 + i]) <= hi + .011, 'load', i, m[4 + i], load, load2)
        check(min(many, many2) * .9 - 10 <= int(m[7]) <= max(many, many2) * 1.1 + 10 and 1 <= int(m[8]) <= (int(m[7]) if MAC else 99999), 'how many processes', m[7], m[8], many, many2)
    def memory():
        """Total, free, cached, available, swap and free swap in MB."""
        if MAC:
            v = lambda k: subprocess.run(['sysctl', '-n', k], capture_output=True, text=True).stdout
            t = subprocess.run(['vm_stat'], capture_output=True, text=True).stdout; page = int(re.search(r'page size of (\d+)', t)[1]); q = lambda k: int(re.search(rf'^{k}: +(\d+)', t, re.M)[1]) * page / 1e6
            free, cached = q('Pages free'), q('File-backed pages') + q('Pages purgeable'); s = [float(z) * 1.048576 for z in re.findall(r'([\d.]+)M', v('vm.swapusage'))]; return int(v('hw.memsize')) / 1e6, free, cached, free + cached, s[0], s[2]
        k = {l.split(':')[0]: int(l.split()[1]) * 1024 / 1e6 for l in open('/proc/meminfo')}; return k['MemTotal'], k['MemFree'], k['Buffers'] + k['Cached'] + k['SReclaimable'], k['MemAvailable'], k['SwapTotal'], k['SwapFree']
    for w in ('--mem', '--free'):
        # On a busy machine much can change between two looks.
        for _ in range(6):
            x = memory(); p = ask(w); y = memory(); m = re.fullmatch(r' +TOTAL +USED +FREE +CACHED +AVAILABLE\nmemory' + r' +(\d+) MB' * 5 + r'\nswap  ' + r' +(\d+) MB' * 3 + r'\n', p.stdout)
            if not m: break
            total, used, free, cached, available, swap, swapped, left = map(int, m.groups()); wrong = [(k, g, i, j) for k, g, i, j in zip(('total', 'free', 'cached', 'available', 'swap', 'free swap'), (total, free, cached, available, swap, left), x, y) if not min(i, j) - x[0] * .02 - 1 <= g <= max(i, j) + x[0] * .02 + 1]
            if not wrong: break
        check(p.returncode == 0 and m, 'memory', w, p.stdout, p.stderr)
        if m: check(not wrong, 'memory beside the system', w, wrong); check(abs(total - x[0]) <= 1 and abs(used + available - total) <= 2 and abs(swapped + left - swap) <= 2, 'memory adds up', p.stdout)
    for w in (['--uptime', '--mem'], ['--uptime', '-f', 'x'], ['--mem', '-f', 'x'], ['--uptime', '1'], ['--mem', ':'], ['--free', '-c'], ['--uptime', '-n', '3'], ['--mem', '-p'], ['--uptime', '-q'], ['--uptime', '--dry-run'], ['--mem', '-s', 'TERM']): p = ask(*w); check(p.returncode == 2 and p.stdout == '' and p.stderr, 'options that do not go together', w, p.returncode, p.stdout)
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
    kid = subprocess.Popen(['sleep', '30'], pass_fds=[socks[0][0].fileno()]); time.sleep(.2); p = ask(f':{port}'); check(f' {kid.pid} ' in p.stdout and len(p.stdout.splitlines()) == 3, 'a shared socket', p.stdout); x = ask('-t', f':{port}'); check((x.returncode, x.stdout.split()) == (0, [str(q) for q in sorted((kid.pid, os.getpid()))]), 'only the numbers of a port', x); kid.kill(); kid.wait(); check(ask('-t', f':{quiet.getsockname()[1]}').returncode == 1, 'no numbers of a port')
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
