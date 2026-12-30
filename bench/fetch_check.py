#!/usr/bin/env python3
"""Checks `fetch` beside the system's curl, against servers of its own on this machine.

    FETCH=./bin/fetch python3 bench/fetch_check.py    OFFLINE=1 leaves out the real https servers, BENCH=1 adds times
    CONTAINER=1 also changes this machine's certificates, names and DNS server, so only as root in a container to throw away

Both make the same call, and have to print the same, end with the same status and send the server the same request.
Where fetch differs on purpose, the check says how. A certificate that nobody vouches for has to be refused."""
import contextlib, gzip, http.server, json, os, random, re, select, shutil, socket, ssl, statistics, struct, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FETCH = str(Path(os.environ.get('FETCH') or Path(__file__).resolve().parent.parent/'bin/fetch').resolve())
CURL = os.environ.get('CURL') or '/usr/bin/curl'
ENV = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy')} | {'LC_ALL': 'C'}
# Whether this is the static Linux build, which finds the list of authorities by itself.
BUILT_IN = b'AWS-LC' in subprocess.run([FETCH, '--version'], capture_output=True).stdout
BIG = random.Random(1).randbytes(1 << 20) * 64
TEXT = b'one\ntwo\0\xff\n' * 50
bad, n, lock, ONCE, TRIES = [], 0, threading.Lock(), [], {}


def check(ok, *what):
    global n
    with lock:
        n += 1
        if not ok: bad.append(what)


class Server(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *_): pass
    def date_time_string(self, *_): return 'Mon, 28 Dec 2026 00:00:00 GMT'
    def version_string(self): return 'check'

    def reply(self, status, body=b'', headers=(), length=None):
        self.send_response(status)
        for k, v in headers: self.send_header(k, v)
        self.send_header('Content-Length', str(len(body) if length is None else length)); self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)

    def answer(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0)); path, _, query = self.path.partition('?')
        try:
            if path == '/echo': self.reply(200, json.dumps([self.command, self.path, sorted((k, v) for k, v in self.headers.items() if k not in ('User-Agent', 'Host')), body.decode('latin-1')]).encode())
            elif path == '/agent': self.reply(200, self.headers.get('User-Agent', '').encode())
            elif path == '/text': self.reply(200, TEXT, [('X-One', '1'), ('X-One', '2')])
            elif path == '/empty': self.reply(204)
            elif path == '/big': self.reply(200, BIG)
            elif path == '/gzip': self.reply(200, gzip.compress(TEXT, mtime=0), [('Content-Encoding', 'gzip')]) if 'gzip' in self.headers.get('Accept-Encoding', '') else self.reply(200, TEXT)
            elif path == '/to': self.reply(int(query.split(',', 1)[0]), b'moved\n', [('Location', query.split(',', 1)[1])])
            elif path == '/once': key, to = query.split(',', 1); ONCE.append(key); self.reply(302, b'moved\n', [('Location', to)])
            elif path == '/cookies': self.reply(int(query or 200), b'have some\n', [('Set-Cookie', 'one=1; Path=/'), ('Set-Cookie', 'two=2; Path=/; Max-Age=9999'), ('Set-Cookie', 'far=3; Domain=example.com')] + ([('Location', '/echo')] if query[:1] == '3' else []))
            elif path == '/later':  # KEY,TIMES,STATUS[,SECONDS]: so many errors first.
                key, times, status, *after = query.split(','); TRIES.setdefault(key, []).append(time.time())
                if len(TRIES[key]) <= int(times): self.reply(int(status), b'not yet\n', [('Retry-After', after[0])] if after else [])
                else: self.reply(200, TEXT)
            elif path == '/drip': self.reply(200, b'one\n', length=8); self.wfile.flush(); time.sleep(1); self.wfile.write(b'two\n')
            elif path == '/status': self.reply(int(query), b'the body of an error\n')
            elif path == '/slow': time.sleep(3); self.reply(200, TEXT)
            elif path == '/stall': self.reply(200, TEXT, length=len(TEXT) + 9); self.wfile.flush(); time.sleep(3); self.close_connection = True
            elif path == '/cut': self.reply(200, TEXT, length=len(TEXT) + 9); self.close_connection = True
            elif path == '/chunks':
                self.send_response(200); self.send_header('Transfer-Encoding', 'chunked'); self.end_headers()
                for part in (b'a\n', b'b' * 5000): self.wfile.write(b'%x\r\n%s\r\n' % (len(part), part))
                self.wfile.write(b'0\r\n\r\n')
            else: self.reply(404, b'nothing here\n')
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError): self.close_connection = True
    do_GET = do_HEAD = do_POST = do_PUT = do_DELETE = do_PATCH = answer


class Proxy(Server):
    """Answers for any address itself, and passes CONNECT on to this machine's port of that number."""
    def answer(self): self.rfile.read(int(self.headers.get('Content-Length') or 0)); self.reply(200, f'proxy {self.command} {self.path} {self.headers.get("Proxy-Authorization")}'.encode())
    do_GET = do_POST = answer
    def do_CONNECT(self):
        self.server.tunnels.append(self.path); self.close_connection = True
        with socket.create_connection(('127.0.0.1', int(self.path.rsplit(':', 1)[1]))) as up:
            self.wfile.write(b'HTTP/1.1 200 OK\r\n\r\n'); ends = [self.connection, up]
            while True:
                for a in select.select(ends, [], [])[0]:
                    data = a.recv(65536)
                    if not data: return
                    ends[a is self.connection].sendall(data)


class Quiet(http.server.ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 128
    def handle_error(self, *_): pass


class Quiet6(Quiet): address_family = socket.AF_INET6


def serve(context=None, kind=Quiet, at='127.0.0.1'):
    s = kind((at, 0), Server)
    if context: s.socket = context.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s.server_address[1]


def run(tool, args, cwd=None, text=b'', env={}): return subprocess.run([tool, *args], cwd=cwd, input=text, capture_output=True, env=ENV | env, timeout=15)


def both(*args, text=b'', status=None, curl=(), env={}):
    """The same call to both. `status` is what fetch ends with where it isn't curl's own, `curl` what only curl needs to be told."""
    a, b = run(CURL, ['-sS', *curl, *args], text=text, env=env), run(FETCH, args, text=text, env=env)
    # Older ones of curl write %c3 where newer ones write %C3 behind -G.
    # When a cookie in a jar expires depends on the second in which it came.
    same = lambda o: re.sub(rb'\t\d{10}\t', b'\tlater\t', re.sub(rb'%[0-9a-fA-F]{2}', lambda m: m[0].upper(), o))
    check(same(a.stdout) == same(b.stdout), 'output', args, a.stdout[:200], b.stdout[:200], b.stderr)
    check(b.returncode == (a.returncode if status is None else status), 'status', args, a.returncode, b.returncode, b.stderr)
    check((b.returncode == 0) == (b.stderr == b''), 'says why, and only then', args, b.returncode, b.stderr)
    return b


def main():
    root = Path(tempfile.mkdtemp())
    try:
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost,IP:127.0.0.1', '-keyout', root/'key', '-out', root/'cert'], check=True, capture_output=True)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(root/'cert', root/'key')
        port = serve(); H = f'http://127.0.0.1:{port}'; S = f'https://localhost:{serve(context)}'
        with socket.socket() as s: s.bind(('127.0.0.1', 0)); closed = f'http://127.0.0.1:{s.getsockname()[1]}'
        with ThreadPoolExecutor(8) as pool:
            jobs = {f.__name__: pool.submit(f, H, S, closed, root) for f in (plain, sending, everyday, cookies, heads, again, report, redirects, errors, files, stopping, trust, usage, certificates, versions, proxies, names) + (() if os.environ.get('OFFLINE') else (public,))}
        if os.environ.get('CONTAINER'): jobs['container'] = ThreadPoolExecutor(1).submit(container, H, S, closed, root)
        for name, job in jobs.items(): check(not job.exception(), 'broke off', name, repr(job.exception()))
        if os.environ.get('BENCH'): bench(H)
    finally: shutil.rmtree(root)
    for b in bad[:20]: print(*b, sep='\n    ')
    print(f'{n} checks, {len(bad)} wrong'); sys.exit(bool(bad))


def plain(H, S, closed, root):
    for path in '/text', '/empty', '/chunks', '/gzip', '/echo?a=b&c=%20': both(H + path)
    both('--compressed', H + '/gzip'); check(run(FETCH, ['--compressed', H + '/gzip']).stdout == TEXT, 'unpacks')
    for path in '/text', '/empty', '/big', '/gzip':
        for flag in '-I', '--head', '-i', '--include': both(flag, H + path)
    both('-g', H + '/echo?[1-3]{a,b}'); both('-A', 'me/1', H + '/agent'); both('--user-agent', '', H + '/agent')
    both(H + '/big'); b = run(FETCH, [H + '/big']); check(b.stdout == BIG, 'all of a large reply')
    check(run(FETCH, [H + '/agent']).stdout.startswith(b'fetch/'), 'its own name')


def sending(H, S, closed, root):
    (root/'form').write_bytes(b'a=1\r\nb=\xc3\xa9\n\0c'); at = f'@{root}/form'; echo = H + '/echo'
    for a in (['-H', 'X-A: b'], ['-H', 'X-A: b', '--header', 'X-C: d: e'], ['-H', 'Accept:'], ['-H', 'X-Empty;'], ['-H', 'User-Agent: me', '-H', 'accept: text/html'],
              ['-d', 'a=b'], ['--data', 'a=b', '-d', 'c=d'], ['-d', ''], ['-d', 'é &='], ['-d', at], ['-d', at, '-d', 'x'], ['--data-raw', '@literal'], ['--data-raw', at], ['--data-raw', '@a', '--data-raw', 'b'],
              ['-d', '{"a": 1}', '-H', 'Content-Type: application/json'], ['-d', 'x' * 100_000], ['-X', 'POST', '-d', 'a=b'], ['-X', 'POST'], ['-X', 'PUT', '-d', 'a'], ['--request', 'PATCH', '--data-raw', 'a'], ['-X', 'DELETE'], ['-X', 'GET'], ['-X', 'GET', '-d', 'a']):
        both(*a, echo)
    both('-d', '@-', echo, text=b'from\nthe input')
    check(b'"@literal"' in run(FETCH, ['--data-raw', '@literal', echo]).stdout, '@ as it is')
    (root/'plain').write_bytes(b'a b\n&=\xc3\xa9'); file = f'{root}/plain'
    for a in (['--data-urlencode', 'q=a b&c=d/~é+%'], ['--data-urlencode', 'a b'], ['--data-urlencode', '=a=b'], ['--data-urlencode', 'n@' + file], ['--data-urlencode', '@' + file], ['--data-urlencode', 'x='],
              ['--data-binary', '@' + file], ['--data-binary', 'a\nb'], ['--data-ascii', 'a'], ['-d', 'a=1', '--data-urlencode', 'b=2 3', '--data-raw', '@c', '--data-binary', 'd', '-d', 'e'], ['--data-raw', 'z', '-d', at]):
        both(*a, echo); both('-G', *a, echo) if b' ' not in (root/'form').read_bytes() and 'a\nb' not in a and a[0] != '--data-binary' and a[-1] != at else None
    for u in echo, echo + '?x=1', echo + '?', echo + '#top', H: both('-G', '-d', 'a=1', '--data-urlencode', 'b=c d', u, status=1 if u == H else None)
    both('-G', echo); both('-G', '-I', '-d', 'a=1', H + '/text'); both('-G', '-X', 'DELETE', '-d', 'a', echo)
    both('-X', 'HEAD', H + '/text', curl=['-I'])


def everyday(H, S, closed, root):
    here = H.removeprefix('http://')
    for u in here + '/text', here + '/echo?a=http', here.replace('127.0.0.1', 'localhost') + '/text', here: both(u, status=1 if u == here else None)
    both('-w', '%{url_effective}', here + '/empty'); both('-G', '-d', 'a=b', here + '/echo'); both(closed.removeprefix('http://'))
    b = both('-4', H.replace('127.0.0.1', 'localhost') + '/text'); check(b.stdout == TEXT, '-4', b)
    for e in 'http://a.b/c', 'x;auto', ';auto': both('-e', e, H + '/echo'); both('-L', '-e', e, H + '/to?302,/echo')
    both('-e', 'x', H + '/to?302,/echo'); both('-N', H + '/big'); both('-N', H + '/chunks')
    p = subprocess.Popen([FETCH, '-N', H + '/drip'], stdout=subprocess.PIPE, env=ENV); t = time.time(); first = os.read(p.stdout.fileno(), 99); took = time.time() - t; rest = p.stdout.read(); check((first, rest, p.wait()) == (b'one\n', b'two\n', 0) and took < .8, '-N passes on each piece', first, rest, took)
    a, b = (run(t, ['-sv', '-H', 'X-A: b', H + '/text'], env={}) for t in (CURL, FETCH)); told = lambda o: [m[1] for m in re.finditer(rb'^(?:[<>] )?((?:GET |HTTP/|[A-Z][A-Za-z-]+: )[^\r\n]*)', o.stderr, re.M) if b'User-Agent' not in m[1]]
    check(b.stdout == TEXT and b.returncode == 0 and told(a) == told(b) and len(told(b)) > 8, '-v', told(a), told(b))
    # The file that -O names.
    d = root/'names'; d.mkdir()
    for u, name in (H + '/text', 'text'), (H + '/text?a=/b', 'text'), (here + '/text#x', 'text'):
        for t in CURL, FETCH: b = run(t, ['-sSO', u], d); check(b.returncode == 0 and b.stdout == b'' and os.listdir(d) == [name] and (d/name).read_bytes() == TEXT, '-O', t, u, b, os.listdir(d)); (d/name).unlink()
    (d/'status').write_bytes(b'old'); b = run(FETCH, ['-O', H + '/status?404'], d); check(b.returncode == 1 and (d/'status').read_bytes() == b'old' and os.listdir(d) == ['status'], '-O leaves the old file', b)
    b = run(FETCH, ['-fsSO', H + '/cut'], d); check(b.returncode == 18 and os.listdir(d) == ['status'], '-O leaves no half', b, os.listdir(d))


def cookies(H, S, closed, root):
    d = root/'jars'; d.mkdir(); echo = H + '/echo'; (d/'in').write_text(f'# Netscape HTTP Cookie File\n127.0.0.1\tFALSE\t/\tFALSE\t0\tkept\tyes\nexample.com\tFALSE\t/\tFALSE\t0\tother\tno\n')
    (d/'heads').write_text('Set-Cookie: h=1\n'); at = str(d/'in')
    for a in (['-b', 'a=1'], ['-b', 'a=1; b=2', '--cookie', 'c=3'], ['-b', at], ['-b', at, '-b', 'x=y'], ['-b', ''], ['-b', str(d/'heads')], ['-b', 'a=1', '-d', 'x=y'], ['-b', 'a=1', '-H', 'X: y']): both(*a, echo)
    # Only newer ones of curl take the @.
    b = run(FETCH, ['-b', '@' + at, echo]); check(b'kept=yes' in b.stdout, '-b @FILE', b)
    b = both('-b', at, echo); check(b'kept=yes' in b.stdout and b'other' not in b.stdout, 'only for its server', b)
    # Given for this address, so it goes no further without -L, and never to another server.
    both('-b', 'a=1', H + '/to?302,/echo'); both('-L', '-b', 'a=1', H + '/to?302,/echo')
    b = run(FETCH, ['-L', '-b', 'a=secret', f'{H}/to?302,{H.replace("127.0.0.1", "localhost")}/echo']); check(b.returncode == 0 and b'/echo' in b.stdout and b'secret' not in b.stdout, 'a cookie goes to no other server', b)
    both('-b', 'a=1', '-H', 'Cookie: b=2', echo)
    both('-L', '-b', '', H + '/cookies?302'); both('-L', H + '/cookies?302')
    both('-b', at, '-c', '-', H + '/cookies'); both('-c', '-', '-w', '%{http_code}\\n', H + '/cookies'); both('-c', '-', H + '/empty')
    said = lambda f: [l for l in f.read_text().splitlines() if l and not l.startswith('# ')]
    for name, args in ('new', ['/cookies']), ('error', ['/cookies?404']), ('to', ['-L', '/cookies?302']):
        for t in CURL, FETCH: run(t, ['-s', '-b', at, '-c', f'{name}-{t == FETCH}', *args[:-1], H + args[-1]], d)
        x, y = (said(d/f'{name}-{t}') for t in (False, True)); check(len(y) == 4 and [l.split('\t')[:4] + l.split('\t')[5:] for l in x] == [l.split('\t')[:4] + l.split('\t')[5:] for l in y], 'the same jar', name, x, y)
    (d/'jar').write_text(''); run(FETCH, ['-c', 'jar', '-b', 'jar', H + '/cookies'], d); b = run(FETCH, ['-c', 'jar', '-b', 'jar', echo], d); check(b'one=1; two=2' in b.stdout or b'two=2; one=1' in b.stdout, 'from one call to the next', b, (d/'jar').read_text())


def heads(H, S, closed, root):
    for a in (['/text'], ['-i', '/text'], ['-I', '/text'], ['-o', '/dev/null', '/text'], ['-L', '/to?302,/text'], ['-w', '%{http_code}', '/empty'], ['/big'], ['-o', '/dev/null', '-w', '%{size_header}', '/text']): both('-D', '-', *a[:-1], H + a[-1])
    both('-D', '-', H + '/status?404', status=1); both('-f', '-D', '-', H + '/status?404')
    d = root/'heads'; d.mkdir(); f = d/'h'
    for i, (args, status) in enumerate(((['/text'], 0), (['-L', '/to?302,/text'], 0), (['/status?404'], 1), (['-f', '/status?404'], 22), (['-I', '/text'], 0))):
        a, b = run(CURL, ['-s', '-D', 'c', *args[:-1], H + args[-1]], d), run(FETCH, ['-s', '-D', 'h', *args[:-1], H + args[-1]], d); check(b.returncode == status and a.stdout == b.stdout and f.read_bytes() == (d/'c').read_bytes() != b'', 'headers in a file', args, b, f.read_bytes())
    f.write_bytes(b'old'); f.chmod(0o640)
    for args, status in ([closed], 7), ([H + '/cut'], 18), (['-m', '.3', H + '/slow'], 28): b = run(FETCH, ['-D', 'h', *args], d); check(b.returncode == status and f.read_bytes() == b'old' and sorted(os.listdir(d)) == ['c', 'h'], 'the old headers stay', args, b, os.listdir(d))
    b = run(FETCH, ['-D', 'h', '-o', 'b', H + '/text'], d); check(b.returncode == 0 and b.stdout == b'' and (d/'b').read_bytes() == TEXT and f.read_bytes().startswith(b'HTTP/1.1 200') and f.stat().st_mode & 0o777 == 0o640, 'both in files', b)
    b = run(FETCH, ['-D', 'h', '-o', 'b', H + '/status?500'], d); check(b.returncode == 1 and (d/'b').read_bytes() == TEXT and f.read_bytes().startswith(b'HTTP/1.1 500') and len(os.listdir(d)) == 3, 'headers of an error, and the old body', b)
    b = run(FETCH, ['-D', 'no/h', '-o', 'b', H + '/once?d,/text'], d); check(b.returncode == 1 and b.stderr and 'd' not in ONCE, 'nowhere for the headers', b)


def again(H, S, closed, root):
    d = root/'again'; d.mkdir(); tries = lambda k: len(TRIES.get(k, []))
    for i, (args, times, status, want) in enumerate(((['--retry', '3'], 2, 503, 3), (['--retry', '1'], 2, 503, 2), ([], 2, 503, 1), (['--retry', '3'], 1, 404, 1), (['--retry', '3', '-f'], 1, 429, 2), (['--retry', '2', '-d', 'x'], 1, 500, 2), (['--retry', '2'], 1, 501, 1), (['--retry', '2'], 1, 408, 2), (['--retry', '2'], 1, 504, 2))):
        out = []
        for t in CURL, FETCH:
            k = f'{i}{t == FETCH}'; b = run(t, ['-s', '--retry-delay', '1', *args, f'{H}/later?{k},{times},{status}']); out.append((tries(k), b.stdout)); check(b.stderr == b'', 'quiet', b)
        check(out[0] == out[1] and out[1][0] == want, 'tries', args, status, out)
        check((b.returncode == 0) == (want > times), 'the last one counts', args, b)
    b = run(FETCH, ['--retry', '2', '--retry-delay', '0.2', '-o', 'f', '-D', 'h', '-w', '%{http_code}', f'{H}/later?file,2,503'], d); check(b.returncode == 0 and b.stdout == b'200' and (d/'f').read_bytes() == TEXT and (d/'h').read_bytes().count(b'HTTP/') == 1 and b.stderr.count(b'Trying again') == 2, 'a file has only the last try', b)
    b = run(FETCH, ['-s', '--retry', '2', f'{H}/later?wait,2,503']); x = TRIES['wait']; check(.9 < x[1] - x[0] < 1.8 < x[2] - x[1] < 2.9, 'waits 1 s, then 2 s', x)
    b = run(FETCH, ['-s', '--retry', '1', '--retry-delay', '0.1', f'{H}/later?asked,1,503,2']); x = TRIES['asked']; check(1.9 < x[1] - x[0] < 2.9, 'waits as long as the server asks', x)
    t = time.time(); b = run(FETCH, ['-s', '-m', '0.3', '--retry', '2', '--retry-delay', '0.1', H + '/slow']); took = time.time() - t; check(b.returncode == 28 and 1.0 < took < 2.5, 'time is up three times', b, took)
    t = time.time(); b = run(FETCH, ['-s', '--retry', '3', closed]); check(b.returncode == 7 and time.time() - t < .8, 'nobody listens', b)
    # A server that starts while we try, which is what this is mostly for.
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]
    def late(): time.sleep(.8); s = Quiet(('127.0.0.1', port), Server); s.serve_forever()
    threading.Thread(target=late, daemon=True).start(); b = run(FETCH, ['-s', '--retry', '20', '--retry-delay', '0.2', '--retry-connrefused', f'127.0.0.1:{port}/text']); check(b.returncode == 0 and b.stdout == TEXT, 'waits for a server', b)


def report(H, S, closed, root):
    known = ' '.join('%{' + k + '}' for k in ('http_code', 'response_code', 'num_redirects', 'num_connects', 'size_header', 'ssl_verify_result', 'size_download', 'size_upload', 'url_effective', 'content_type', 'redirect_url', 'remote_ip', 'remote_port'))
    for a in ['/text'], ['-d', 'a=b', '/echo'], ['/empty'], ['-I', '/text'], ['-X', 'GET', f'/to?302,/text'], ['-L', f'/to?302,/text']: both('-w', known + '\\n%%\\t%x\\q', *a[:-1], H + a[-1], curl=['-A', 'fetch/0.5.0'])
    both('-w', '%{http_code}', H + '/status?404', status=1); both('-w', '%{http_code}', '-f', H + '/status?404'); both('-w', '[%{http_code}]', closed); both('-s', '-o', '/dev/null', '-w', '%{http_code} %{size_download}\\n', H + '/big')
    out = run(FETCH, ['-w', '%{time_total} %{time_connect} %{speed_download}', H + '/empty']).stdout.split(); check(len(out) == 3 and 0 < float(out[1]) < float(out[0]) < 5 and len(out[0].split(b'.')[1]) == 6, 'times', out)
    b = run(FETCH, ['-w', '%{nope}', H + '/once?w,/text']); check(b.returncode == 2 and b.stdout == b'' and 'w' not in ONCE, 'an unknown value sends nothing', b)


def redirects(H, S, closed, root):
    for status in 301, 302, 303, 307, 308:
        to = f'{H}/to?{status},/echo'
        both('-L', to); both('-L', '-i', to); both('-L', '-I', to); both(to, curl=['-L']); both('-L', '-d', 'a=b', to); both('-L', '-X', 'PUT', '-d', 'a', to)
        # What was given for this address goes no further without -L.
        for a in ['-d', 'a=b'], ['-H', 'A: b'], ['-X', 'DELETE']: both(*a, to)
    for times in 3, 10, 11: both('-L', H + '/to?302,' * times + '/echo', curl=['--max-redirs', '10'])
    other = H.replace('127.0.0.1', 'localhost')
    b = both('-L', '-H', 'Authorization: secret', '-H', 'Cookie: secret', f'{H}/to?302,{other}/echo'); check(b'secret' not in b.stdout and b.returncode == 0, 'a login goes to no other server', b.stdout)
    for to in f'file://{root}/cert', 'ftp://127.0.0.1/x':
        b = run(FETCH, ['-L', f'{H}/to?302,{to}']); check(b.returncode == 1 and b'CERTIFICATE' not in b.stdout, 'leads away from the web', to, b.returncode, b.stderr)
    b = run(FETCH, ['-k', '-L', f'{S}/to?302,{H}/text']); check(b.returncode == 1 and TEXT not in b.stdout, 'from https to http', b.returncode, b.stderr)


def errors(H, S, closed, root):
    for status in 400, 404, 500, 503:
        u = f'{H}/status?{status}'
        both(u, status=1); both('-i', u, status=1); both('-I', u, status=1); both('-f', u); both('-fI', u); both('-fsS', u)
        b = run(FETCH, ['-fs', u]); check((b.returncode, b.stdout, b.stderr) == (22, b'', b''), 'quiet', b)
        b = run(FETCH, ['-s', u]); check((b.returncode, b.stderr) == (1, b'') and b.stdout, 'quiet, with a body', b)
        check(str(status).encode() in run(FETCH, ['-f', u]).stderr, 'names the status', status)
    both(closed); both('http://nowhere.invalid/'); both(H + '/cut')
    check(run(FETCH, ['-s', closed]).stderr == b'' and run(FETCH, ['-sS', closed]).stderr != b'', '-S')


def files(H, S, closed, root):
    d = root/'files'; d.mkdir(); f = d/'f'
    def only(*names): check(sorted(p.name for p in d.iterdir()) == sorted(names), 'nothing left behind', names, os.listdir(d))
    b = run(FETCH, ['-o', 'f', H + '/text'], d); check(b.returncode == 0 and b.stdout == b.stderr == b'' and f.read_bytes() == TEXT, 'a new file', b)
    run(CURL, ['-s', '-o', 'c', H + '/text'], d); check((d/'c').stat().st_mode == f.stat().st_mode, 'permissions of a new file', oct(f.stat().st_mode)); (d/'c').unlink()
    f.write_bytes(b'old'); f.chmod(0o640)
    for args, status in (['-m', '0.4', H + '/stall'], 28), ([H + '/cut'], 18), ([H + '/status?404'], 1), (['-f', H + '/status?500'], 22), ([closed], 7), ([S + '/text'], 60):
        for name, left in ('f', ['f']), ('g', ['f']):
            b = run(FETCH, ['-o', name, *args], d); check(b.returncode == status and b.stderr, 'status with -o', args, status, b); check(f.read_bytes() == b'old' and f.stat().st_mode & 0o777 == 0o640, 'the old file stays', args); only(*left)
    b = run(FETCH, ['--output', 'f', H + '/big'], d); check(b.returncode == 0 and f.read_bytes() == BIG and f.stat().st_mode & 0o777 == 0o640, 'takes the place of the old file', b.stderr); only('f')
    b = run(FETCH, ['-i', '-o', 'f', H + '/text'], d); check(f.read_bytes().startswith(b'HTTP/1.1 200') and f.read_bytes().endswith(TEXT), 'headers in the file')
    b = run(FETCH, ['-o', 'f', H + '/empty'], d); check(b.returncode == 0 and f.read_bytes() == b'', 'an empty reply')
    (d/'link').symlink_to('f'); b = run(FETCH, ['-o', 'link', H + '/text'], d); check((d/'link').is_symlink() and f.read_bytes() == TEXT, 'through a link'); (d/'link').unlink()
    b = run(FETCH, ['-o', '/dev/null', H + '/text'], d); check(b.returncode == 0 and b.stdout == b'' and Path('/dev/null').is_char_device(), 'a device', b)
    b = run(FETCH, ['-o', '-', H + '/text'], d); check(b.stdout == TEXT, '- is the output')
    for to in '.', 'no/f': b = run(FETCH, ['-o', to, H + '/text'], d); check(b.returncode == 1 and b.stderr, 'nowhere to write', to, b)
    only('f')


def stopping(H, S, closed, root):
    for path in '/slow', '/stall':
        t = time.time(); both('-m', '0.5', H + path); took = time.time() - t; check(.9 < took < 2.5, 'stops in time', path, took)
    b = both('-m', '20', H + '/text'); check(b.returncode == 0, 'in time')
    # The reader has enough. That is no error to tell about.
    # It is a matter of luck whether libcurl or the last flush notices, so many times.
    for take in [10, 100_000, 5_000_000] * 15:
        p = subprocess.Popen([FETCH, H + '/big'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV); p.stdout.read(take); p.stdout.close(); why = p.stderr.read()
        check(p.wait(10) == 23 and why == b'', 'a reader that leaves', take, p.returncode, why)


def trust(H, S, closed, root):
    for u in S, S.replace('localhost', '127.0.0.1'):
        b = both(u + '/text'); check(b.returncode == 60 and b.stdout == b'', 'refuses a certificate that nobody vouches for', b)
        both('-k', u + '/text'); both('--insecure', '-d', 'a', u + '/echo')
    b = run(FETCH, ['-s', S + '/text']); check(b.returncode == 60 and b.stdout == b.stderr == b'', 'refuses it quietly', b)


def sign(root, name, san, ca='ca', alone=False, expired=False):
    """A key and a certificate, signed by `ca` or by itself."""
    def openssl(*a): subprocess.run(['openssl', *a], check=True, capture_output=True, cwd=root)
    (root/f'{name}.cnf').write_text(f'[req]\ndistinguished_name=n\nprompt=no\nx509_extensions=e\n[n]\nCN={name}\n[e]\n' + ('basicConstraints=critical,CA:TRUE\n' if san is None else f'subjectAltName={san}\n'))
    if alone or san is None: openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-config', f'{name}.cnf', '-keyout', f'{name}.key', '-out', f'{name}.pem')
    else:
        openssl('req', '-newkey', 'rsa:2048', '-nodes', '-config', f'{name}.cnf', '-keyout', f'{name}.key', '-out', f'{name}.csr')
        if expired:
            (root/'db').write_text(''); (root/'serial').write_text('1234\n'); (root/'issue.cnf').write_text('[ca]\ndefault_ca=c\n[c]\ndatabase=db\nserial=serial\nnew_certs_dir=.\ndefault_md=sha256\npolicy=p\n[p]\ncommonName=supplied\n')
            openssl('ca', '-batch', '-config', 'issue.cnf', '-cert', f'{ca}.pem', '-keyfile', f'{ca}.key', '-in', f'{name}.csr', '-startdate', '20260101000000Z', '-enddate', '20260201000000Z', '-extfile', f'{name}.cnf', '-extensions', 'e', '-out', f'{name}.pem', '-notext')
        else: openssl('x509', '-req', '-in', f'{name}.csr', '-CA', f'{ca}.pem', '-CAkey', f'{ca}.key', '-set_serial', str(random.getrandbits(60)), '-days', '2', '-extfile', f'{name}.cnf', '-extensions', 'e', '-out', f'{name}.pem')


def secure(root, name, **limits):
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(root/f'{name}.pem', root/f'{name}.key')
    for k, v in limits.items(): c.set_ciphers(v) if k == 'ciphers' else setattr(c, k, v)
    return serve(c)


def certificates(H, S, closed, root):
    d = root/'ca'; d.mkdir(); sign(d, 'ca', None); sign(d, 'other', None)
    here = 'DNS:localhost,IP:127.0.0.1'
    sign(d, 'good', here); sign(d, 'expired', here, expired=True); sign(d, 'elsewhere', 'DNS:example.com'); sign(d, 'alone', here, alone=True); sign(d, 'stranger', here, ca='other')
    at = {n: f'https://localhost:{secure(d, n)}/text' for n in ('good', 'expired', 'elsewhere', 'alone', 'stranger')}
    file, folder, empty = {'SSL_CERT_FILE': str(d/'ca.pem')}, d/'hashed', d/'empty'; folder.mkdir(); empty.mkdir()
    name = subprocess.run(['openssl', 'x509', '-hash', '-noout', '-in', d/'ca.pem'], check=True, capture_output=True, text=True).stdout.strip(); shutil.copy(d/'ca.pem', folder/f'{name}.0')
    ways = [file] + ([{'SSL_CERT_DIR': str(folder)}, {'SSL_CERT_DIR': str(folder), 'SSL_CERT_FILE': str(d/'other.pem')}] if BUILT_IN else [])
    for env in ways:
        b = run(FETCH, [at['good']], env=env); check(b.returncode == 0 and b.stdout == TEXT, 'an authority that is named', env, b)
        b = run(FETCH, [at['good'].replace('localhost', '127.0.0.1')], env=env); check(b.returncode == 0 and b.stdout == TEXT, 'an address in the certificate', env, b)
        b = run(FETCH, ['-L', f'{H}/to?302,{at["good"]}'], env=env); check(b.returncode == 0 and b.stdout == TEXT, 'from http to https', env, b)
        for n in ('expired', 'elsewhere', 'alone') + (() if 'other' in str(env) else ('stranger',)):
            for args in [at[n]], [f'{H}/to?302,{at[n]}'], ['-d', 'secret', at[n]]:
                b = run(FETCH, args, env=env); check(b.returncode == 60 and b.stdout == b'' and b.stderr, 'refuses', n, args, env, b)
            b = run(FETCH, ['-k', at[n]], env=env); check(b.returncode == 0 and b.stdout == TEXT, '-k', n, b)
    # Without the name of an authority none of them is known, and a list that isn't there is no reason to go without.
    for n in at: b = run(FETCH, [at[n]]); check(b.returncode == 60 and b.stdout == b'', 'refuses without a name', n, b)
    (d/'noise').write_bytes(b'nothing\n')
    for env in {'SSL_CERT_FILE': str(d/'gone')}, {'SSL_CERT_FILE': str(d/'noise')}, *([{'SSL_CERT_DIR': str(empty)}, {'SSL_CERT_DIR': str(d/'gone')}] if BUILT_IN else []):
        b = run(FETCH, [at['good']], env=env); check(b.returncode in (60, 77) and b.stdout == b'' and b.stderr, 'refuses with a list that is no use', env, b)
        b = run(FETCH, [H + '/text'], env=env); check(b.returncode == 0 and b.stdout == TEXT, 'http needs no list', env, b)
    # A public server isn't vouched for by an authority of ours. On macOS the system's list counts too, as for its curl.
    if not os.environ.get('OFFLINE') and sys.platform != 'darwin': b = run(FETCH, ['-m', '20', 'https://example.com'], env=file); check(b.returncode == 60 and b.stdout == b'', 'only the list that is named', b)


def versions(H, S, closed, root):
    d = root/'tls'; d.mkdir(); sign(d, 'ca', None); sign(d, 'good', 'DNS:localhost'); v = ssl.TLSVersion; env = {'SSL_CERT_FILE': str(d/'ca.pem')}
    import warnings; warnings.simplefilter('ignore', DeprecationWarning)
    for top, status in (v.TLSv1_1, 35), (v.TLSv1_2, 0), (v.TLSv1_3, 0):
        port = secure(d, 'good', ciphers='DEFAULT:@SECLEVEL=0', minimum_version=top, maximum_version=top)
        if status:
            old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); old.check_hostname = False; old.verify_mode = ssl.CERT_NONE; old.set_ciphers('DEFAULT:@SECLEVEL=0'); old.minimum_version = top
            with contextlib.suppress(ssl.SSLError), socket.create_connection(('127.0.0.1', port)) as raw, old.wrap_socket(raw) as t: check(t.version() == 'TLSv1.1', 'the old server works', t.version())
        for flags in [], ['-k']: b = run(FETCH, [*flags, f'https://localhost:{port}/text'], env=env); check((b.returncode, b.stdout) == (status, b'' if status else TEXT), 'TLS', top, flags, b)
    b = run(FETCH, ['--version']); check(b.returncode == 0 and b.stdout.startswith(b'fetch ') and b'\nlibcurl/' in b.stdout, 'names its libraries', b); check(run(FETCH, ['-V']).stdout == b.stdout, '-V')
    if BUILT_IN:
        pins = dict(l.split()[0].split('=') for l in (Path(__file__).resolve().parent.parent/'linux/fetch/libs.sh').read_text().splitlines() if l.startswith(('CURL=', 'AWSLC=', 'ZLIB=')))
        check(b.stdout.decode().split()[2:] == [f'libcurl/{pins["CURL"]}', f'AWS-LC/{pins["AWSLC"]}', f'zlib/{pins["ZLIB"]}'], 'the versions that linux/fetch/libs.sh names, and nothing else', b.stdout, pins)


def proxies(H, S, closed, root):
    s = Quiet(('127.0.0.1', 0), Proxy); s.tunnels = []; threading.Thread(target=s.serve_forever, daemon=True).start(); P = f'http://127.0.0.1:{s.server_address[1]}'
    port = S.rsplit(':', 1)[1]; far = 'http://far.invalid/x'
    b = both(far, env={'http_proxy': P}); check(b.stdout == b'proxy GET http://far.invalid/x None', 'http_proxy', b)
    b = both('-d', 'a', far, env={'http_proxy': P.replace('//', '//me:word@')}); check(b'Basic bWU6d29yZA==' in b.stdout, 'a login for the proxy', b)
    both(far, env={'all_proxy': P}); both(far, env={'ALL_PROXY': P}); both(far, env={'HTTP_PROXY': P}); both(far, env={'https_proxy': P})
    for skip in '127.0.0.1', '*', 'far.invalid,127.0.0.1': b = both(H + '/text', env={'http_proxy': P, 'no_proxy': skip}); check(b.stdout == TEXT, 'no_proxy', skip, b)
    both(H + '/text', env={'http_proxy': P, 'NO_PROXY': '127.0.0.1'}); b = both(H + '/text', env={'http_proxy': P, 'no_proxy': 'far.invalid'}); check(b.stdout.startswith(b'proxy'), 'not in no_proxy', b)
    for env in {'https_proxy': P}, {'HTTPS_PROXY': P}:
        b = both('-k', S + '/text', env=env); check(b.stdout == TEXT and s.tunnels[-1:] == [f'localhost:{port}'], 'https_proxy', b, s.tunnels)
        b = both(S + '/text', env=env); check(b.returncode == 60 and b.stdout == b'', 'checks the certificate behind a proxy', b)
    n = len(s.tunnels); both('-k', S + '/text', env={'https_proxy': P, 'no_proxy': 'localhost'}); check(len(s.tunnels) == n, 'no_proxy for https', s.tunnels)
    both(far, env={'http_proxy': closed})


def names(H, S, closed, root):
    check(run(FETCH, [H.replace('127.0.0.1', 'localhost') + '/text']).stdout == TEXT, 'localhost')
    try: port = serve(kind=Quiet6, at='::1')
    except OSError: return
    b = both(f'http://[::1]:{port}/text'); check(b.stdout == TEXT, 'IPv6', b); both('-6', f'http://localhost:{port}/text'); both('-4', f'http://localhost:{port}/text')


class Dns(threading.Thread):
    """A DNS server on 127.0.0.1:53 with a few names. An answer with many addresses is cut short over UDP, as it has to be."""
    def __init__(self):
        super().__init__(daemon=True); self.asked = []; self.udp = socket.socket(type=socket.SOCK_DGRAM); self.udp.bind(('127.0.0.1', 53)); self.tcp = socket.create_server(('127.0.0.1', 53))
        threading.Thread(target=self.streams, daemon=True).start(); self.start()

    def answer(self, q, how):
        at, name = 12, []
        while q[at]: name.append(q[at + 1:at + 1 + q[at]].decode()); at += q[at] + 1
        kind = struct.unpack('>H', q[at + 1:at + 3])[0]; name = '.'.join(name); self.asked.append((name, kind, how))
        have = {('plain.test', 1): ['127.0.0.1'], ('six.test', 28): ['::1'], ('short.lan.test', 1): ['127.0.0.1'], ('many.test', 1): ['127.0.0.1'] * 200}
        found = have.get((name, kind), []); known = any(n == name for n, _ in have); cut = how == 'udp' and len(found) > 20
        body = b'' if cut else b''.join(b'\xc0\x0c' + struct.pack('>HHIH', kind, 1, 60, len(a)) + a for a in (socket.inet_pton(socket.AF_INET6 if kind == 28 else socket.AF_INET, x) for x in found))
        return q[:2] + struct.pack('>HHHHH', 0x8180 | (0x200 if cut else 0) | (0 if known else 3), 1, 0 if cut else len(found), 0, 0) + q[12:at + 5] + body

    def run(self):
        while True:
            q, who = self.udp.recvfrom(4096)
            if b'silent' not in q: self.udp.sendto(self.answer(q, 'udp'), who)

    def streams(self):
        while True:
            c, _ = self.tcp.accept()
            with contextlib.suppress(Exception), c:
                c.settimeout(3); n = struct.unpack('>H', c.recv(2, socket.MSG_WAITALL))[0]; a = self.answer(c.recv(n, socket.MSG_WAITALL), 'tcp'); c.sendall(struct.pack('>H', len(a)) + a); c.recv(1)


def container(H, S, closed, root):
    """What only changing the machine can show. Runs after the rest."""
    port = H.rsplit(':', 1)[1]; d = root/'machine'; d.mkdir(); sign(d, 'ca', None); sign(d, 'good', 'DNS:localhost'); good = f'https://localhost:{secure(d, "good")}'
    certs, bundle = Path('/etc/ssl/certs'), Path('/etc/ssl/certs/ca-certificates.crt'); dns = Dns(); old = Path('/etc/resolv.conf').read_text(); hosts = Path('/etc/hosts').read_text()
    Path('/etc/resolv.conf').write_text('nameserver 127.0.0.1\nsearch nothing.test lan.test\n'); Path('/etc/hosts').write_text(hosts + '127.0.0.1 only-in-hosts\n')
    for name in 'plain.test', 'only-in-hosts', 'short', 'many.test':
        b = run(FETCH, [f'http://{name}:{port}/text']); check(b.returncode == 0 and b.stdout == TEXT, 'finds', name, b, dns.asked[-6:])
    check(('many.test', 1, 'tcp') in dns.asked, 'a large answer comes over TCP', dns.asked)
    with contextlib.suppress(OSError):
        six = serve(kind=Quiet6, at='::1'); b = run(FETCH, [f'http://six.test:{six}/text']); check(b.returncode == 0 and b.stdout == TEXT, 'a name with only an IPv6 address', b)
    b = run(FETCH, [f'http://missing.test:{port}/']); check(b.returncode == 6, 'a name that nobody has', b)
    t = time.time(); b = run(FETCH, ['-m', '1', f'http://silent.test:{port}/']); took = time.time() - t; check(b.returncode == 28 and .9 < took < 2, 'stops in time for a DNS server that says nothing', b, took)
    Path('/etc/resolv.conf').write_text(old); Path('/etc/hosts').write_text(hosts)
    if not bundle.exists() or not BUILT_IN: return
    whole = bundle.read_bytes(); b = run(FETCH, [good + '/text']); check(b.returncode == 60 and b.stdout == b'', 'an authority of ours is unknown', b)
    bundle.write_bytes(whole + (d/'ca.pem').read_bytes())
    for args, sent in (['-d', 'a=b', '-L', good + '/echo'], b'"a=b"'), (['-i', good + '/text'], TEXT), (['-L', '-i', f'{H}/to?302,{good}/text'], TEXT), (['-m', '9', good + '/text'], TEXT):
        b = run(FETCH, args); check(b.returncode == 0 and b.stdout.count(sent) == 1, 'an authority that is only in the file', args, b)
    b = run(FETCH, [f'{good}/to?302,{H}/text']); check(b.returncode == 1 and TEXT not in b.stdout, 'no way back to http', b)
    bundle.write_bytes(whole); name = subprocess.run(['openssl', 'x509', '-hash', '-noout', '-in', d/'ca.pem'], check=True, capture_output=True, text=True).stdout.strip()
    (certs/f'{name}.0').write_bytes((d/'ca.pem').read_bytes()); b = run(FETCH, [good + '/text']); check(b.returncode == 0 and b.stdout == TEXT, 'an authority in the folder', b)
    # The first server is known from the folder, and the one that it leads to only from the file. The first is asked once.
    sign(d, 'late', None); sign(d, 'second', 'DNS:localhost', ca='late'); second = f'https://localhost:{secure(d, "second")}'; bundle.write_bytes(whole + (d/'ca.pem').read_bytes() + (d/'late.pem').read_bytes())
    for first in f'{good}/once?{{}},{second}/text', f'{good}/once?{{}},{good}/to?302,{second}/text':
        key = f'k{len(ONCE)}'; b = run(FETCH, [first.format(key)]); check(b.returncode == 0 and b.stdout == TEXT and ONCE.count(key) == 1, 'goes on where the redirect led', b, ONCE)
    bundle.write_bytes(whole); shutil.move(bundle, d/'bundle'); b = run(FETCH, [f'{H}/to?302,{good}/text']); check(b.returncode == 0 and b.stdout == TEXT, 'from http to https with only a folder', b); shutil.move(d/'bundle', bundle); (certs/f'{name}.0').unlink()
    away = '/etc/ssl/away'; shutil.move(certs, away)
    b = run(FETCH, [good + '/text']); check(b.returncode == 77 and b.stdout == b'' and b'SSL_CERT_FILE' in b.stderr, 'no list, no connection', b)
    b = run(FETCH, ['-L', f'{H}/to?302,{good}/text']); check(b.returncode == 60 and b.stdout == b'', 'no list, and a redirect to https', b)
    check(run(FETCH, [H + '/text']).stdout == TEXT, 'http without a list'); check(run(FETCH, ['-k', good + '/text']).stdout == TEXT, '-k without a list'); shutil.move(away, certs)


def usage(H, S, closed, root):
    for a in ([], ['--nope', H], ['-Z', H], ['--proxy', 'x', H], [H, H], ['file:///etc/passwd'], ['ftp://127.0.0.1'], ['ftp.localhost'], ['file:/etc/passwd'], ['-O', H], ['-O', '-o', 'x', H + '/text'], ['-o', 'x', '-D', 'x', H], ['-4', '-6', H], ['--retry', 'x', H], ['-b', 'a=b\nc: d', H], ['-K', '-', H], ['-X', 'BREW', H], ['-X'], ['-m', 'soon', H], ['-m', '-1', H], ['-H', 'bad', H], ['-H', 'a: b\nc: d', H], ['-I', '-d', 'x', H], ['-s', '-m', 'x', H]):
        b = run(FETCH, a); check(b.returncode == 2 and b.stdout == b'' and b.stderr, 'refuses', a, b)
    b = run(FETCH, ['--help']); check(b.returncode == 0 and b'--max-time' in b.stdout, 'help')


def public(H, S, closed, root):
    b = both('https://example.com'); check(b.returncode == 0 and b'Example Domain' in b.stdout, 'a real server', b)
    b = run(FETCH, ['-sI', 'https://example.com']).stdout.split(b'\r\n')[0]; check(b.split()[:2] == [b'HTTP/2' if b'nghttp2' in run(FETCH, ['--version']).stdout else b'HTTP/1.1', b'200'], 'the version of HTTP', b)
    for name in 'expired', 'wrong.host', 'self-signed', 'untrusted-root':
        b = run(FETCH, ['-m', '20', f'https://{name}.badssl.com/']); check(b.returncode == 60 and b.stdout == b'', 'refuses', name, b)


def bench(H):
    def race(what, url, runs):
        times = {CURL: [], FETCH: []}
        for i in range(runs + 1):
            for t in (CURL, FETCH)[::1 if i % 2 else -1]:
                at = time.perf_counter(); p = subprocess.run([t, '-s', url], stdout=subprocess.DEVNULL, env=ENV); took = (time.perf_counter() - at) * 1e3; check(p.returncode == 0, 'race', t, url)
                if i: times[t].append(took)
        a, b = times[CURL], times[FETCH]
        print(f'{what:24} curl {statistics.median(a):7.1f} ms (best {min(a):6.1f})   fetch {statistics.median(b):7.1f} ms (best {min(b):6.1f})   {runs} runs each')
    race('local, 550 bytes', H + '/text', 100); race('local, 64 MB', H + '/big', 15); race('https://example.com', 'https://example.com', 25)


if __name__ == '__main__': main()
