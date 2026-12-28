#!/usr/bin/env python3
"""Checks `waitfor` with real files, processes, ports and commands, all at the same time.

waitfor_check.py [--compare]    --compare also times it beside the loops and pauses that agents write."""
import atexit, os, shutil, socket, statistics, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

W = os.environ.get('WAITFOR') or str(Path(__file__).resolve().parent.parent/'bin/waitfor')
T = Path(tempfile.mkdtemp(prefix='wf-')); atexit.register(shutil.rmtree, T, True); CASES = []


def case(f): CASES.append(f); return f
def run(*a, most=60, env=None):
    t = time.monotonic()
    try: p = subprocess.run([W, *map(str, a)], capture_output=True, text=True, timeout=most, env=env)
    except subprocess.TimeoutExpired: return None, 'hangs', most
    return p.returncode, p.stdout + p.stderr, time.monotonic() - t
def later(s, f): t = threading.Timer(s, f); t.daemon = True; t.start()
def add(p, text):
    with open(p, 'a') as f: f.write(text)
def near(t, want): return want - .1 <= t <= want + 1.5  # The machine may be busy.


@case
def a_line_written_later():
    f = T/'a.log'; f.write_text('start\n'); later(1, lambda: add(f, 'x\nBUILD OK\n')); c, o, t = run('BUILD (OK|FAILED)', f)
    return c == 0 and near(t, 1) and f'{f}:3: BUILD OK' in o, c, o, t
@case
def a_line_already_there():
    f = T/'b.log'; f.write_text('BUILD OK\n'); c, o, t = run('OK', f); return c == 0 and t < 1, c, o, t
@case
def a_file_that_comes_later():
    f = T/'c.log'; later(1, lambda: f.write_text('DONE\n')); c, o, t = run('DONE', f); return c == 0 and near(t, 1), c, o, t
@case
def a_file_that_is_replaced():
    f = T/'d.log'; f.write_text('a much longer first text\n'); n = T/'d.new'; n.write_text('DONE\n'); later(1, lambda: os.replace(n, f)); c, o, t = run('DONE', f)
    return c == 0 and near(t, 1) and ':1: DONE' in o, c, o, t
@case
def a_file_that_is_emptied():
    f = T/'e.log'; f.write_text('a much longer first text\n'); later(1, lambda: f.write_text('DONE\n')); c, o, t = run('DONE', f); return c == 0 and near(t, 1), c, o, t
@case
def a_line_in_two_parts():
    f = T/'f.log'; f.write_text('DO'); later(.7, lambda: add(f, 'NE\n')); c, o, t = run('^DONE$', f); return c == 0 and near(t, .7), c, o, t
@case
def a_large_file():
    f = T/'g.log'; f.write_bytes(b'nothing to see in this line\n' * 1_500_000 + b'DONE\n'); c, o, t = run('DONE', f, '-n', 1); return c == 0 and t < 5 and ':1500001: DONE' in o and o.endswith('last lines:\nDONE\n'), c, o, t
@case
def the_time_runs_out():
    f = T/'h.log'; f.write_text('one\ntwo\n'); c, o, t = run('DONE', f, '-t', 1); return c == 124 and near(t, 1) and 'not yet' in o and 'two' in o, c, o, t
@case
def the_time_runs_out_without_a_file():
    c, o, t = run('DONE', T/'never.log', '-t', 1); return c == 124 and near(t, 1), c, o, t
@case
def the_program_ends_without_the_line():
    f = T/'i.log'; f.write_text(''); p = subprocess.Popen(['sh', '-c', f'sleep 1; echo crashed >> {f}'])
    threading.Thread(target=p.wait).start(); c, o, t = run('DONE', f, '-p', p.pid); return c == 1 and near(t, 1) and 'crashed' in o and 'gave up' in o, c, o, t
@case
def the_line_just_before_the_end_counts():
    f = T/'j.log'; f.write_text(''); p = subprocess.Popen(['sh', '-c', f'sleep 1; echo DONE >> {f}']); threading.Thread(target=p.wait).start(); c, o, t = run('DONE', f, '-p', p.pid); return c == 0 and near(t, 1), c, o, t
@case
def a_program_by_name_ends():
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(1.5)', 'wf-named-one']); threading.Thread(target=p.wait).start(); c, o, t = run('-p', 'wf-named-one'); return c == 0 and near(t, 1.5) and 'has ended' in o, c, o, t
@case
def the_shell_around_it_doesnt_count():
    # `until ! pgrep -f NAME` in `sh -c` finds its own shell and never ends.
    t = time.monotonic(); p = subprocess.run(['sh', '-c', f'{sys.executable} -c "import time; time.sleep(1)" wf-own-shell & {W} -p wf-own-shell -t 20; exit $?'], capture_output=True, text=True); t = time.monotonic() - t; return p.returncode == 0 and near(t, 1) and 'has ended' in p.stdout, p.returncode, p.stdout, t
@case
def two_that_wait_for_the_same():
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(1.5)', 'wf-shared']); threading.Thread(target=p.wait).start()
    with ThreadPoolExecutor(2) as x: r = list(x.map(lambda _: run('-p', 'wf-shared', '-t', 20), range(2)))
    return all(c == 0 and near(t, 1.5) for c, _, t in r), r
@case
def a_program_nobody_asked_about():
    # It has ended, but its parent hasn't taken note, so the kernel still knows it.
    p = subprocess.Popen(['sleep', '1']); c, o, t = run('-p', p.pid, '-t', 20); p.wait(); return c == 0 and t < 4, c, o, t
@case
def no_such_program():
    c, o, t = run('-p', 'wf-nobody-has-this-name'); return c == 0 and t < 3 and 'no process' in o, c, o, t
@case
def a_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; later(1, s.listen); c, o, t = run(f':{port}'); s.close(); return c == 0 and near(t, 1), c, o, t
@case
def a_port_over_ipv6():
    s = socket.socket(socket.AF_INET6); s.bind(('::1', 0)); s.listen(); c, o, t = run(f':{s.getsockname()[1]}'); s.close(); return c == 0 and t < 1.5, c, o, t
@case
def a_command():
    f = T/'k'; later(1, lambda: f.write_text('x')); c, o, t = run('-c', f'echo tried; test -e {f}'); return c == 0 and near(t, 1) and 'tried' in o, c, o, t
@case
def a_command_that_hangs():
    c, o, t = run('-c', 'sleep 30', '-t', 1); return c == 124 and t < 4, c, o, t
@case
def an_empty_file_isnt_there_yet():
    f = T/'l'; f.write_text(''); later(1, lambda: f.write_text('x')); c, o, t = run(f); return c == 0 and near(t, 1), c, o, t
@case
def a_file_that_stays_empty():
    f = T/'l2'; f.write_text(''); c, o, t = run(f, '-t', 1); g = run(T/'l3', '-t', 1); return c == 124 and 'is there, but empty' in o and 'empty' not in g[1], c, o, t, g
@case
def a_folder():
    c, o, t = run(T); return c == 0 and t < 1, c, o, t
@case
def words_that_dont_fit():
    r = [run(), run(':0'), run('a', 'b', 'c'), run('(', T/'b.log')]; return all(c == 2 for c, _, _ in r), r

@case
def a_file_rewritten_with_the_same_size():
    f = T/'m.log'; f.write_text('WAIT\n'); later(.7, lambda: f.write_text('DONE\n')); c, o, t = run('DONE', f, '-t', 4); return c == 0 and near(t, .7) and ':1: DONE' in o, c, o, t
@case
def a_large_file_changed_in_its_middle():
    f = T/'n.log'; f.write_bytes(b'nothing\n' * 50_000)
    def change():
        with open(f, 'r+b') as h: h.seek(200_000); h.write(b'DONE   \n')
    later(.7, change); c, o, t = run('DONE', f, '-t', 5, '-n', 0); return c == 0 and near(t, .7) and ':25001: DONE' in o, c, o, t
@case
def a_file_rewritten_doesnt_join_its_old_text():
    f = T/'o.log'; f.write_text('DO'); later(.7, lambda: f.write_text('xxNE\n')); c, o, t = run('DONE', f, '-t', 2); return c == 124, c, o, t
@case
def a_line_that_goes_on_in_the_next_piece():
    f = T/'p.log'; f.write_bytes(b'x\n' * (2 ** 19 - 2) + b'DONEmore\n'); c, o, t = run('^DONE$', f, '-t', 1, '-n', 0); return c == 124, c, o, t
@case
def a_pipe_is_refused():
    f = T/'q'; os.mkfifo(f); a = run('DONE', f, '-t', 1, most=5); b = run(T, T, '-t', 1); return a[0] == 2 and b[0] == 2 and 'cannot use' in a[1], a, b
@case
def a_pipe_is_there():
    f = T/'r'; later(.7, lambda: os.mkfifo(f)); c, o, t = run(f, '-t', 3, most=6); return c == 0 and near(t, .7), c, o, t
@case
def what_a_program_leaves_at_its_end_counts():
    # The try that runs while it ends fails. One more is made after that.
    f = T/'s'; p = subprocess.Popen(['sh', '-c', f'sleep 1; echo x > {f}']); threading.Thread(target=p.wait).start(); c, o, t = run('-c', f'test -e {f} || {{ sleep 3; false; }}', '-p', p.pid, '-t', 20); return c == 0 and t < 8, c, o, t
@case
def a_command_that_never_succeeds_ends_with_the_program():
    p = subprocess.Popen(['sleep', '1']); threading.Thread(target=p.wait).start(); c, o, t = run('-c', 'false', '-p', p.pid, '-t', 20); return c == 1 and t < 6, c, o, t

@case
def a_file_replaced_by_its_twin():
    # Same size, same time, same first and last 64 KB. Only the middle and the file itself are others.
    f = T/'u.log'; g = T/'u.new'; d = bytearray(b'nothing\n' * 50_000); f.write_bytes(d); d[200_000:200_008] = b'DONE   \n'; g.write_bytes(d); at = f.stat().st_mtime_ns; os.utime(g, ns=(at, at))
    later(.7, lambda: os.replace(g, f)); c, o, t = run('DONE', f, '-t', 4, '-n', 0); return c == 0 and near(t, .7) and ':25001: DONE' in o, c, o, t
@case
def a_file_rewritten_with_its_old_time():
    f = T/'v.log'; f.write_bytes(b'nothing\n' * 50_000); at = f.stat().st_mtime_ns
    def change():
        with open(f, 'r+b') as h: h.seek(200_000); h.write(b'DONE   \n')
        os.utime(f, ns=(at, at))
    later(.7, change); c, o, t = run('DONE', f, '-t', 4, '-n', 0); return c == 0 and near(t, .7), c, o, t

@case
def a_new_process_with_the_old_number():
    # A real process that stays, and a `ps` that says from its second answer on that it was born a second later.
    p = subprocess.Popen(['sleep', '20']); b = T/'ps-bin'; b.mkdir(); n = T/'ps-asked'
    (b/'ps').write_text(f"""#!/bin/sh
echo x >> {n}
if [ $(wc -l < {n}) -gt 1 ]; then s=2 a=00:00; else s=1 a=00:00; fi
case "$*" in *lstart*) echo "{p.pid} 1 S Thu Dec 24 23:10:1$s 2026 sleep 20";; *) echo "{p.pid} 1 S $a sleep 20";; esac
"""); (b/'ps').chmod(0o755)
    c, o, t = run('-p', p.pid, '-t', 3, env={**os.environ, 'PATH': f'{b}:{os.environ["PATH"]}'}); p.kill(); p.wait(); return c == 0 and 'has ended' in o and t < 3, c, o, t


def compare():
    """From the moment the line is written to the end of the wait. The start of the wait is moved on each round."""
    ways = {'sleep 25; tail': lambda f: f'sleep 25; tail -5 {f}', 'until grep; sleep 5': lambda f: f'until grep -q DONE {f}; do sleep 5; done; tail -5 {f}', 'waitfor': lambda f: f'{W} DONE {f}'}
    def one(way, i):
        f = T/f'cmp-{i}-{abs(hash(way))}'; f.write_text(''); written = []
        later(6 + i * 1.3, lambda: (written.append(time.monotonic()), add(f, 'DONE\n'))); subprocess.run(['sh', '-c', ways[way](f)], capture_output=True); return time.monotonic() - written[0]
    with ThreadPoolExecutor(32) as x: got = {w: [x.submit(one, w, i) for i in range(9)] for w in ways}
    for w, r in got.items(): v = sorted(j.result() for j in r); print(f'{w:22} median {statistics.median(v):6.2f} s, worst {v[-1]:6.2f} s after the line was written')


with ThreadPoolExecutor(8) as x: results = list(x.map(lambda f: (f.__name__, f()), CASES))
bad = [(n, r[1:]) for n, r in results if not r[0]]
for b in bad: print('DIFFERENT', *b)
print(f'{len(results) - len(bad)} of {len(results)} hold')
if '--compare' in sys.argv: compare()
sys.exit(bool(bad))
