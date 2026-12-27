#!/usr/bin/env python3
"""Checks what `gitlook` says about origin against `git rev-list --count`, in made-up checkouts and in REPO..."""
import os, random, subprocess, sys, tempfile
from pathlib import Path

TOOL = os.environ.get('GITLOOK') or str(Path(__file__).resolve().parent.parent/'bin/gitlook')
bad, n = [], 0


def git(d, *a, ok=True):
    p = subprocess.run(['git', '-C', str(d), '-c', 'user.name=t', '-c', 'user.email=t@example.com', *a], capture_output=True, text=True)
    assert p.returncode == 0 or not ok, (a, p.stderr)
    return p.stdout.strip() if p.returncode == 0 else ''


def wanted(d):
    main = git(d, 'symbolic-ref', '-q', '--short', 'refs/remotes/origin/HEAD', ok=False)
    main = main or next((f'origin/{b}' for b in ('main', 'master') if git(d, 'rev-parse', '-q', '--verify', f'refs/remotes/origin/{b}', ok=False)), '')
    if not main: return 'no main branch of origin to compare with'
    def far(ref):
        behind, ahead = git(d, 'rev-list', '--left-right', '--count', f'{ref}...HEAD').split()
        return f'even with {ref}' if ahead == behind == '0' else f'{ahead} ahead, {behind} behind {ref}'
    out, own = [far(main)], git(d, 'symbolic-ref', '-q', '--short', 'HEAD', ok=False)
    if own and f'origin/{own}' != main: out.append(far(f'origin/{own}') if git(d, 'rev-parse', '-q', '--verify', f'refs/remotes/origin/{own}', ok=False) else f'no origin/{own}')
    return '; '.join(out)


def check(d, what):
    global n
    n += 1; got = subprocess.run([TOOL, str(d)], capture_output=True, text=True).stdout.splitlines(); want = wanted(d)
    if len(got) < 2 or got[1] != want: bad.append((what, got[:3], want))


with tempfile.TemporaryDirectory() as t:
    t = Path(t); r = random.Random(4); up = t/'up'; up.mkdir(); git(up, 'init', '-q', '-b', 'main')
    def commit(d): git(d, 'commit', '-q', '--allow-empty', '-m', 'x')
    commit(up); check(up, 'no origin'); git(t, 'clone', '-q', str(up), 'a'); a = t/'a'; check(a, 'just cloned')
    for i in range(12):
        name = f'feat/{i}'; git(a, 'checkout', '-q', '-b', name, r.choice(['origin/main', 'HEAD']), '--no-track')
        for _ in range(r.randrange(4)): commit(a)
        check(a, 'new branch')
        if r.random() < .6: git(a, 'push', '-q', 'origin', name); check(a, 'pushed')
        for _ in range(r.randrange(3)): commit(up)
        git(a, 'fetch', '-q'); check(a, 'main moved on'); commit(a); check(a, 'one more')
        if r.random() < .5: git(a, 'merge', '-q', '--no-edit', 'origin/main'); check(a, 'merged')
    git(a, 'pack-refs', '--all'); git(a, 'gc', '-q'); check(a, 'packed')
    git(a, 'checkout', '-q', '--detach', 'HEAD~1'); check(a, 'detached')
    git(a, 'worktree', 'add', '-q', '-b', 'side', str(t/'w'), 'origin/main'); commit(t/'w'); check(t/'w', 'worktree')
    git(a, 'remote', 'set-head', 'origin', '--delete'); check(a, 'origin without HEAD')
    git(t, 'clone', '-q', '--depth', '1', f'file://{up}', 's'); check(t/'s', 'shallow'); commit(t/'s'); check(t/'s', 'shallow and ahead')
    git(t, 'init', '-q', 'none'); assert subprocess.run([TOOL, str(t/'none')], capture_output=True).returncode == 0
for d in sys.argv[1:]: check(d, d)
print(f'{n} checks, {len(bad)} wrong')
for b in bad[:15]: print('  ', *b)
sys.exit(bool(bad))
