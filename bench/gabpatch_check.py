#!/usr/bin/env python3
"""Checks `gabpatch` and `dif` against each other, `git` and the system's own `patch`.

Random texts are changed at random. A diff has to turn the old one into the new one, and back again with -R. Whatever
is refused has to leave every file as it was, down to its time and permissions."""
import os, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent/'bin'
PATCH = str(Path(os.environ.get('GABPATCH') or os.environ.get('PATCH') or BIN/'gabpatch').resolve())
DIF = str(Path(os.environ.get('DIF') or BIN/'dif').resolve())
SYSTEM = '/usr/bin/patch' if os.path.exists('/usr/bin/patch') else None
ROUNDS = int(os.environ.get('ROUNDS', 150))
ENV = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1', 'LC_ALL': 'C'}
bad, n = [], 0


def check(ok, *what):
    global n
    n += 1
    if not ok: bad.append(what)


def run(cmd, d, text=b''): return subprocess.run(cmd, cwd=d, input=text, capture_output=True, env=ENV)


def tree(d):
    """Every file below a folder: what it holds and whether it can be run."""
    return {str(p.relative_to(d)): (p.read_bytes(), p.stat().st_mode & 0o111 != 0) for p in sorted(Path(d).rglob('*')) if p.is_file() and '.git' not in p.relative_to(d).parts}


def stamps(d): return {str(p.relative_to(d)): (p.lstat().st_ino, p.lstat().st_mtime_ns, p.lstat().st_mode) for p in Path(d).rglob('*')}


def fill(d, files):
    for name, (text, runs) in files.items():
        p = Path(d)/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text); p.chmod(0o755 if runs else 0o644)


WORDS = [b'', b'', b' ', b'a', b'b', b'-- x', b'++ y', b'- z', b'@@ -1 +1 @@', b'\ttab', b'cr\r', b'\\ No newline at end of file', b'\xff\x00\xfe', 'é'.encode(), b'long ' * 40]
NAMES = ['a.txt', 'dir/b.txt', 'dir/deep/c', 'with blank.txt', 'tab\there', 'quote"d', 'back\\slash', 'é/ü.txt', 'line\nbreak', 'x b/x']


def text(r, size, plain=False):
    out = b''.join(r.choice([w for w in WORDS if not plain or b'\0' not in w]) + b'\n' for _ in range(size))
    return out[:-1] if out and r.random() < .25 else out


def change(r, old, plain=False):
    lines = old.splitlines(keepends=True) if b'\r' not in old else [l + b'\n' for l in old.split(b'\n')[:-1]] + ([old.split(b'\n')[-1]] if old.split(b'\n')[-1] else [])
    for _ in range(r.randint(1, 4)):
        at = r.randint(0, len(lines)); lines[at:at + r.choice([0, 0, 1, 2, 5])] = text(r, r.choice([0, 1, 1, 3]), plain).splitlines(keepends=True) if plain else [r.choice(WORDS) + b'\n' for _ in range(r.choice([0, 1, 1, 3]))]
    out = b''.join(l if l.endswith(b'\n') or i == len(lines) - 1 else l + b'\n' for i, l in enumerate(lines))
    return out[:-1] if out.endswith(b'\n') and r.random() < .15 else out


def one(seed, root):
    """One pair of texts through dif and patch. Gives the checks back, since many run side by side."""
    r = random.Random(seed); out = []; d = Path(root)/f'one{seed}'; d.mkdir()
    old = text(r, r.choice([0, 1, 3, 12, 60])); new = change(r, old); u = r.choice(['0', '1', '3', '10']); flag = r.choice([[], ['--suppress-blank-empty']])
    (d/'old').write_bytes(old); (d/'new').write_bytes(new); p = run([DIF, '-a', '-U', u, *flag, 'old', 'new'], d); diff = p.stdout; out.append((p.returncode == int(old != new), 'dif status', seed))
    if flag and u != '0':
        # Git writes the same lines, but counts a hunk of one line and names functions in its own way.
        g = run(['git', '-c', 'diff.suppressBlankEmpty=true', 'diff', '--no-index', '--text', f'-U{u}', 'old', 'new'], d).stdout
        out.append((b'\n \n' not in b'\n' + diff and (b'\n \n' not in g), 'an empty line with a blank', seed))
    if old == new: return out
    def go(*a, have):
        f = d/'f'; f.write_bytes(have); f.chmod(0o640); q = run([PATCH, *a, 'f'], d, diff); return q, f.read_bytes(), f.stat().st_mode & 0o777
    for a, have, want in ([], old, new), (['-R'], new, old):
        q, got, mode = go(*a, have=have); out.append((q.returncode == 0 and got == want and mode == 0o640, 'round trip', a, seed, u, flag, q.stderr, diff[:300]))
        q, got, _ = go('--dry-run', *a, have=have); out.append((q.returncode == 0 and got == have and q.stdout == b'would patch f\n', 'dry run', a, seed, q.stdout, q.stderr))
    # The system's patch may shift a hunk or skip lines. Where it does neither, both have to agree.
    if SYSTEM and b'\0' not in old + new and not flag:
        (d/'s').write_bytes(old); q = run([SYSTEM, '-s', '-F0', 's'], d, diff)
        if q.returncode == 0: out.append(((d/'s').read_bytes() == new, 'the system reads dif differently', seed, u))
    # A line in the way: refused, and nothing written.
    if u != '0' and old:
        wrong = b'something else\n' + old; q, got, _ = go(have=wrong); out.append((q.returncode == 1 and got == wrong and b'Nothing was changed' in q.stderr, 'moved lines', seed, q.returncode, q.stderr))
    cut = diff[:r.randrange(len(diff) - 1)]; q = run([PATCH, 'f'], d, cut)
    out.append((q.returncode in (0, 1, 2), 'a crash on a patch that is cut off', seed, q.returncode)); return out


def many(seed, root):
    """A folder of files that change, come and go, as Git tells it."""
    r = random.Random(seed); out = []; base = Path(root)/f'many{seed}'; a = {}; b = {}
    for name in r.sample(NAMES, r.randint(1, len(NAMES))):
        kind = r.choice(['edit', 'edit', 'edit', 'new', 'gone', 'same', 'mode']); t = text(r, r.choice([0, 1, 8, 40]), True); runs = r.random() < .3
        if kind != 'new': a[name] = (t, runs)
        if kind != 'gone': b[name] = (change(r, t, True) if kind == 'edit' else t, not runs if kind == 'mode' or r.random() < .1 else runs)
    repo = base/'repo'; repo.mkdir(parents=True); git = lambda *x: run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.invalid', '-c', 'core.fileMode=true', *x], repo)
    git('init', '-q'); fill(repo, a); git('add', '-A'); git('commit', '-qm', 'a', '--allow-empty'); [(repo/x).unlink() for x in a]; fill(repo, b); git('add', '-A')
    diff = git('diff', '--cached', '--no-renames', '--text', *r.choice([[], ['-U0'], ['-U1']])).stdout
    if not diff: return out
    for way, have, want in ([], a, b), (['-R'], b, a):
        d = base/('back' if way else 'there'); d.mkdir(); fill(d, have); (base/'p').write_bytes(diff); before = stamps(d)
        q = run([PATCH, '--dry-run', *way, '-i', str(base/'p')], d); out.append((q.returncode == 0 and stamps(d) == before, 'git, dry run', way, seed, q.stderr))
        q = run([PATCH, *way, '-p1', '--input', str(base/'p')], d); out.append((q.returncode == 0 and tree(d) == want, 'git', way, seed, q.stderr, q.stdout)); out.append((not list(d.rglob('.gabpatch.*')), 'something is left over', seed))
        # The second time nothing fits. The first file that doesn't must keep all others from being written.
        before = stamps(d); q = run([PATCH, *way], d, diff)
        if q.returncode: out.append((stamps(d) == before, 'refused, but something was written', seed, q.stderr))
    return out


def by_hand(root):
    def fresh(**files):
        d = Path(tempfile.mkdtemp(dir=root))
        for k, v in files.items(): (d/k).write_bytes(v)
        return d
    good = b'--- a/x\n+++ b/x\n@@ -1 +1 @@\n-1\n+2\n'; miss = good.replace(b'/x', b'/y').replace(b'-1\n', b'-9\n')
    # One file fits and the other doesn't, whichever comes first.
    for p in (good + miss, miss + good):
        d = fresh(x=b'1\n', y=b'1\n'); before = stamps(d); q = run([PATCH, '-p1'], d, p); check(q.returncode == 1 and stamps(d) == before and b"doesn't fit y" in q.stderr, 'half a patch', q.stderr)
    # The second hunk of a file doesn't fit.
    d = fresh(x=b'1\n2\n3\n4\n5\n'); before = stamps(d); q = run([PATCH], d, b'--- x\n+++ x\n@@ -1 +1 @@\n-1\n+one\n@@ -5 +5 @@\n-6\n+six\n'); check(q.returncode == 1 and stamps(d) == before and b'line 7 ' in q.stderr, 'the second hunk', q.stderr)
    d = fresh(); q = run([PATCH, '-p1'], d, good); check(q.returncode == 2 and not list(d.iterdir()), 'a missing file', q.stderr)
    d = fresh(x=b'1\n'); q = run([PATCH], d, good); check(q.returncode == 2 and b'-p 1' in q.stderr, 'a hint for -p', q.stderr)
    for a in (['-p1'], ['-p', '1'], ['--strip', '1']): d = fresh(x=b'1\n'); q = run([PATCH, *a], d, good); check(q.returncode == 0 and (d/'x').read_bytes() == b'2\n' and q.stdout == b'patched x\n', a, q.stderr)
    d = fresh(x=b'1\n'); check(run([PATCH, '-p', '2'], d, good).returncode == 2, 'too many folders cut')
    d = fresh(x=b'1\n'); check(run([PATCH, '-i', 'nope'], d).returncode == 2, 'no such patch'); check(run([PATCH, '--nope'], d).returncode not in (0, 101), 'an unknown option'); check(run([PATCH], d, b'').returncode == 2, 'an empty patch')
    # Two names, of which one or both are there.
    p = good.replace(b'a/x', b'o').replace(b'b/x', b'n'); d = fresh(o=b'1\n'); check(run([PATCH], d, p).returncode == 0 and (d/'o').read_bytes() == b'2\n', 'the name that is there'); d = fresh(o=b'1\n', n=b'1\n'); q = run([PATCH], d, p); check(q.returncode == 2 and b'Name the file' in q.stderr, 'two names', q.stderr)
    # Links: neither the file nor a folder on the way may be one.
    away = fresh(x=b'1\n'); d = fresh(); (d/'x').symlink_to(away/'x'); (d/'l').symlink_to(away)
    for name in (b'x', b'l/x', b'../' + away.name.encode() + b'/x', str(away/'x').encode()): q = run([PATCH, '-p0'], d, good.replace(b'a/x', name).replace(b'b/x', name)); check(q.returncode == 2 and (away/'x').read_bytes() == b'1\n', 'outside the folder', name, q.stderr)
    # A folder that nobody may write to.
    if os.getuid(): d = fresh(); (d/'s').mkdir(); (d/'s/x').write_bytes(b'1\n'); (d/'y').write_bytes(b'1\n'); (d/'s').chmod(0o555); q = run([PATCH, '-p1'], d, good.replace(b'/x', b'/y') + good.replace(b'/x', b'/s/x')); (d/'s').chmod(0o755); check(q.returncode == 2 and (d/'y').read_bytes() == b'1\n' and len(list(d.rglob('*'))) == 3, 'a folder without write access', q.stderr)
    # The same after new folders were made: they go again.
    if os.getuid(): d = fresh(); (d/'s').mkdir(mode=0o555); q = run([PATCH, '-p1'], d, b'--- /dev/null\n+++ b/n/m/x\n@@ -0,0 +1 @@\n+1\n--- /dev/null\n+++ b/s/x\n@@ -0,0 +1 @@\n+1\n'); check(q.returncode == 2 and [x.name for x in d.rglob('*')] == ['s'], 'new folders are left over', q.stderr); (d/'s').chmod(0o755)
    # What Git writes for links, renames, binary files and merges.
    d = fresh(x=b'1\n' * 9, b=bytes(range(256)) * 9); git = lambda *a: run(['git', '-c', 'user.name=x', '-c', 'user.email=x@example.invalid', *a], d)
    git('init', '-q'); git('add', '-A'); git('commit', '-qm', 'a')
    def refused(what, part, *a):
        git('add', '-A'); p = git('diff', '--cached', *a).stdout; git('stash', '-q'); git('stash', 'drop', '-q'); before = stamps(d/'x'); q = run([PATCH], d, p); check(p and q.returncode == 2 and part in q.stderr, what, q.stderr, p[:200])
    (d/'x').rename(d/'z'); refused('a rename', b'renames', '-M'); (d/'l').symlink_to('x'); refused('a link', b'symbolic'); (d/'b').write_bytes(b'\0' * 99); refused('a binary file', b'binary'); (d/'b').write_bytes(b'\0' * 99); refused('a binary patch', b'binary', '--binary')
    # A mail from Git, with its message before and its version after, and two commits in one.
    for t in (b'2\n', b'3\n'): (d/'x').write_bytes(t); git('add', '-A'); git('commit', '-qm', 'say it\n\nand more')
    p = git('format-patch', '-2', '--stdout').stdout; q = run([PATCH, '-R'], d, p); check(q.returncode == 0 and (d/'x').read_bytes() == b'1\n' * 9, 'two mails back', q.stderr); q = run([PATCH], d, p); check(q.returncode == 0 and (d/'x').read_bytes() == b'3\n', 'two mails', q.stderr)
    # diff -N, which marks a file that isn't there with the start of 1970, wherever this machine is.
    d = fresh(); (d/'a').mkdir(); (d/'b').mkdir(); (d/'b/n').write_bytes(b'1\n'); (d/'a/g').write_bytes(b'1\n'); p = run(['diff', '-ruN', 'a', 'b'], d).stdout; w = d/'w'; w.mkdir(); (w/'g').write_bytes(b'1\n'); q = run([PATCH, '-p1'], w, p); check(q.returncode == 0 and tree(w) == {'n': (b'1\n', False)}, 'diff -N', q.stderr, p); q = run([PATCH, '-p1', '-R'], w, p); check(q.returncode == 0 and tree(w) == {'g': (b'1\n', False)}, 'diff -N back', q.stderr)
    # The same new file twice doesn't double its text.
    (w/'n').write_bytes(b'1\n'); check(run([PATCH, '-p1'], w, p).returncode == 2 and (w/'n').read_bytes() == b'1\n', 'a new file that is there')
    # A large one, through the mapped path.
    big = b''.join(b'line %d\n' % i for i in range(200_000)); new = big.replace(b'line 77\n', b'').replace(b'line 199999\n', b'the end'); d = fresh(o=big, n=new, f=big); q = run([PATCH, 'f'], d, run([DIF, 'o', 'n'], d).stdout); check(q.returncode == 0 and (d/'f').read_bytes() == new, 'a large file', q.stderr)


root = tempfile.mkdtemp(prefix='gabpatch-check.')
try:
    # Nearly all the time goes into starting programs, so a few run side by side.
    with ThreadPoolExecutor(4) as pool:
        for part in [*pool.map(lambda s: one(s, root), range(ROUNDS)), *pool.map(lambda s: many(s, root), range(ROUNDS // 3))]:
            for c in part: check(*c)
    by_hand(root)
finally: shutil.rmtree(root, ignore_errors=True)
print(f'{n} checks, {len(bad)} wrong' + ('' if SYSTEM else ' (no /usr/bin/patch here to compare with)'))
for b in bad[:15]: print('  ', *(str(x)[:300] for x in b))
sys.exit(bool(bad))
