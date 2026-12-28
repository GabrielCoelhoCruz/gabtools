#!/usr/bin/env python3
"""Checks `fetch` beside the system's curl, against servers of its own on this machine.

    FETCH=./bin/fetch python3 bench/fetch_check.py    OFFLINE=1 leaves out the real https servers, BENCH=1 adds times

Both make the same call, and have to print the same, end with the same status and send the server the same request.
Where fetch differs on purpose, the check says how. A certificate that nobody vouches for has to be refused."""
import gzip, http.server, json, os, random, shutil, socket, ssl, statistics, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FETCH = str(Path(os.environ.get('FETCH') or Path(__file__).resolve().parent.parent/'bin/fetch').resolve())
CURL = os.environ.get('CURL') or '/usr/bin/curl'
ENV = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy')} | {'LC_ALL': 'C'}
BIG = random.Random(1).randbytes(1 << 20) * 64
TEXT = b'one\ntwo\0\xff\n' * 50
bad, n, lock = [], 0, threading.Lock()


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


class Quiet(http.server.ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 128
    def handle_error(self, *_): pass


def serve(context=None):
    s = Quiet(('127.0.0.1', 0), Server)
    if context: s.socket = context.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s.server_address[1]


def run(tool, args, cwd=None, text=b''): return subprocess.run([tool, *args], cwd=cwd, input=text, capture_output=True, env=ENV, timeout=15)


def both(*args, text=b'', status=None, curl=()):
    """The same call to both. `status` is what fetch ends with where it isn't curl's own, `curl` what only curl needs to be told."""
    a, b = run(CURL, ['-sS', *curl, *args], text=text), run(FETCH, args, text=text)
    check(a.stdout == b.stdout, 'output', args, a.stdout[:200], b.stdout[:200], b.stderr)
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
            jobs = {f.__name__: pool.submit(f, H, S, closed, root) for f in (plain, sending, redirects, errors, files, stopping, trust, usage) + (() if os.environ.get('OFFLINE') else (public,))}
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
    b = both(H + '/big'); check(b.stdout == BIG, 'all of a large reply')
    check(run(FETCH, [H + '/agent']).stdout.startswith(b'fetch/'), 'its own name')


def sending(H, S, closed, root):
    (root/'form').write_bytes(b'a=1\r\nb=\xc3\xa9\n\0c'); at = f'@{root}/form'; echo = H + '/echo'
    for a in (['-H', 'X-A: b'], ['-H', 'X-A: b', '--header', 'X-C: d: e'], ['-H', 'Accept:'], ['-H', 'X-Empty;'], ['-H', 'User-Agent: me', '-H', 'accept: text/html'],
              ['-d', 'a=b'], ['--data', 'a=b', '-d', 'c=d'], ['-d', ''], ['-d', 'é &='], ['-d', at], ['-d', at, '-d', 'x'], ['--data-raw', '@literal'], ['--data-raw', at], ['--data-raw', '@a', '--data-raw', 'b'],
              ['-d', '{"a": 1}', '-H', 'Content-Type: application/json'], ['-d', 'x' * 100_000], ['-X', 'POST', '-d', 'a=b'], ['-X', 'POST'], ['-X', 'PUT', '-d', 'a'], ['--request', 'PATCH', '--data-raw', 'a'], ['-X', 'DELETE'], ['-X', 'GET'], ['-X', 'GET', '-d', 'a']):
        both(*a, echo)
    both('-d', '@-', echo, text=b'from\nthe input')
    check(b'"@literal"' in run(FETCH, ['--data-raw', '@literal', echo]).stdout, '@ as it is')
    both('-X', 'HEAD', H + '/text', curl=['-I'])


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


def usage(H, S, closed, root):
    for a in ([], ['--nope', H], ['-Z', H], ['--proxy', 'x', H], [H, H], ['file:///etc/passwd'], ['ftp://127.0.0.1'], ['localhost'], ['-X', 'BREW', H], ['-X'], ['-m', 'soon', H], ['-m', '-1', H], ['-H', 'bad', H], ['-H', 'a: b\nc: d', H], ['-I', '-d', 'x', H], ['-s', '-m', 'x', H]):
        b = run(FETCH, a); check(b.returncode == 2 and b.stdout == b'' and b.stderr, 'refuses', a, b)
    b = run(FETCH, ['--help']); check(b.returncode == 0 and b'--max-time' in b.stdout, 'help')


def public(H, S, closed, root):
    b = both('https://example.com'); check(b.returncode == 0 and b'Example Domain' in b.stdout, 'a real server', b)
    a, b = (run(t, ['-sI', 'https://example.com']).stdout.split(b'\r\n')[0] for t in (CURL, FETCH)); check(a == b and b'200' in b, 'the version of HTTP', a, b)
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
