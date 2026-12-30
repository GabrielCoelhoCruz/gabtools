#!/usr/bin/env python3
"""Compares `spot` with a plain search in Python, on names that stand in a folder: every line with the name has to be counted
once, as a definition, a use or a word, and a name with a slip in it has to lead to one that is there.

spot_check.py [FOLDER] [NAMES] [SEED]. SPOT names another build. Needs rg, for which files count."""
import os, random, re, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent.parent
spot = os.environ.get("SPOT", str(here/"bin/spot")); root = Path(sys.argv[1] if len(sys.argv) > 1 else here).resolve()
count = int(sys.argv[2]) if len(sys.argv) > 2 else 300; r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
files = [root/f for f in subprocess.run(["rg", "--files", "-0", "--hidden", "-g", "!.git", "-g", "!.venv"], cwd=root, capture_output=True, text=True).stdout.split("\0") if f]
texts = {}
for f in files:
    if f.is_file() and not f.is_symlink() and b"\0" not in (d := f.read_bytes())[:8192]: texts[f] = d
lines, WORD = {}, re.compile(rb"[A-Za-z0-9_\x80-\xff]+")
for f, d in texts.items():
    for l in d.split(b"\n"):
        for w in set(WORD.findall(l)): lines[w] = lines.get(w, 0) + 1
names = [w.decode() for w in lines if re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_]{2,40}", w)]
bad = 0
def ask(*a): p = subprocess.run([spot, "-n", "0", "-b", "0", *a], cwd=root, capture_output=True, text=True, errors="replace"); return p.stdout, p.returncode
for w in r.sample(names, min(count, len(names))):
    out, status = ask(w)
    defined = 0
    if out.startswith("defined"): defined = len(re.findall(r"^  \S.*?:\d+: ", re.split(r"^(?:files|used|also)", out, maxsplit=1, flags=re.M)[0], re.M))
    used = sum(int(x) for x in re.findall(r"^used: (\d+) lines", out, re.M)); words = sum(int(x) for x in re.findall(r"^(?:also|only) as a word.*?: (\d+) lines", out, re.M))
    if defined + used + words != lines[w.encode()] or status: bad += 1; print(f"{w}: {lines[w.encode()]} lines, spot says {defined} + {used} + {words}, status {status}")
low = {re.sub("[_-]", "", n).lower() for n in names}; lost = tried = 0
for w in r.sample([n for n in names if len(re.sub("_", "", n)) >= 6], min(count // 3, len(names))):
    i = r.randrange(1, len(w) - 1); s = r.choice([w[:i] + w[i + 1:], w[:i] + w[i + 1] + w[i] + w[i + 2:], w[:i] + w[i] + w[i:]])
    if re.sub("_", "", s).lower() in low or s in names: continue
    tried += 1; out, _ = ask(s)
    if w not in out: lost += 1; print(f"{s}: {w} isn't offered: {out[:160]!r}")
print(f"{min(count, len(names))} names, {bad} wrong; {tried} slips, {lost} lost"); sys.exit(bool(bad or lost > tried // 20))
