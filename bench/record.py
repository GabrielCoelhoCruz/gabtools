#!/usr/bin/env python3
"""Runs the tools in a fresh clone of ripgrep and writes what they print to bench/results/commands.json, for docs/index.html.

record.py    Needs the tools on the PATH, git, gh, nc and the network. Port 3000 has to be free.
"""
import json, shutil, subprocess, time
from pathlib import Path
OUT = Path(__file__).resolve().parent/'results/commands.json'
ROOT = Path('/tmp/gabtools-demo'); REPO = ROOT/'ripgrep'
def sh(c): return subprocess.run(c, shell=True, cwd=REPO, text=True, capture_output=True, timeout=60)

if ROOT.exists(): shutil.rmtree(ROOT)
ROOT.mkdir()
subprocess.run(['git', 'clone', '-q', 'https://github.com/BurntSushi/ripgrep', REPO], check=True)
sh('git switch -qc faster-walk')
readme = REPO/'README.md'; readme.write_text(readme.read_text().replace('ripgrep (rg)', 'ripgrep (`rg`)', 1)+'\nA line for the demo.\n')

COMMANDS = [  # (command, what it is for, what runs beside it)
 ("look 'fn is_match' crates", 'Finds text. A few lines from each file, then the full count.', None),
 ('look crates/core/main.rs:40-46', 'Or prints exactly these lines.', None),
 ('gitlook -n 3', 'Branch, changes and last commits in one answer.', None),
 ('ghlook 50 -R GabrielCoelhoCruz/gabtools', 'A pull request: checks, reviews and open threads.', None),
 ("waitfor 'passed|FAIL' test.log", 'Waits for a line in a log and ends right then.', '(echo "running 24 tests"; sleep 1.4; echo "test result: ok. 24 passed; 0 failed") > test.log'),
 ('procs :3000', 'Who listens on this port.', 'exec nc -l 127.0.0.1 3000'),
 ('loc .', 'Lines of code by language.', None),
]
done = []
for command, what, beside in COMMANDS:
    b = subprocess.Popen(beside, shell=True, cwd=REPO) if beside else None
    if b: time.sleep(.3)
    r = sh(command)
    if b: b.kill(); b.wait()
    if r.returncode or not r.stdout.strip(): raise SystemExit(f'{command}: status {r.returncode}\n{r.stdout}{r.stderr}')
    done.append({'command': command, 'what': what, 'output': r.stdout.rstrip()})
    (REPO/'test.log').unlink(missing_ok=True)
OUT.write_text(json.dumps({'date': time.strftime('%Y-%m-%d'), 'repo': 'https://github.com/BurntSushi/ripgrep', 'commit': sh('git rev-parse HEAD').stdout.strip(), 'commands': done}, indent=1, ensure_ascii=False)+'\n')
shutil.rmtree(ROOT)
print(OUT)
