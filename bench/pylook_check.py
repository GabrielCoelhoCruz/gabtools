#!/usr/bin/env python3
"""Runs `pylook check` over Python's own library, which is right: it may find no fault in the syntax and hardly anything else.
Then it takes a token out of files and counts how many of those that Python refuses `pylook` refuses too.

pylook_check.py [FILES] [SEED]. PYLOOK names another build."""
import io, os, random, re, shutil, subprocess, sys, tempfile, tokenize, warnings
from pathlib import Path
warnings.simplefilter("ignore")
pylook = os.environ.get("PYLOOK", str(Path(__file__).resolve().parent.parent/"bin/pylook")); count = int(sys.argv[1]) if len(sys.argv) > 1 else 400
r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); lib = Path(os.__file__).resolve().parent
def right(t):
    try: compile(t, "x", "exec", dont_inherit=True); return True
    except (SyntaxError, ValueError): return False
def check(folder): return re.findall(r"^(.+?):(\d+):\d+: ([\w-]+): (.*)", subprocess.run([pylook, "check", "-a", "-u", "-n", "0", "-C", folder], capture_output=True, text=True).stdout, re.M)
with tempfile.TemporaryDirectory() as d:
    d = Path(d).resolve(); a = d/"lib"; shutil.copytree(lib, a, ignore=shutil.ignore_patterns("site-packages", "__pycache__", "*.so", "*.a", "test", "data", "lib2to3", "config-*"))
    files = [f for f in a.rglob("*.py")]; found = check(a)
    syntax = [x for x in found if x[2] == "syntax" and right((a/x[0]).read_bytes())]; other = [x for x in found if x[2] != "syntax"]
    for x in syntax: print(*x)
    b = d/"broken"; b.mkdir(); wrong = {}
    for i in range(count):
        f = r.choice(files)
        try: t = f.read_text(); toks = [k for k in tokenize.generate_tokens(io.StringIO(t).readline) if k.string.strip() and k.type != tokenize.COMMENT]
        except Exception: continue
        if not toks: continue
        k = r.choice(toks); ls = t.splitlines(True)
        if k.start[0] != k.end[0]: continue
        l = ls[k.start[0] - 1]; ls[k.start[0] - 1] = l[:k.start[1]] + " " + l[k.end[1]:]; t = "".join(ls)
        (b/f"m{i}.py").write_text(t); wrong[f"m{i}.py"] = not right(t)
    said = {x[0] for x in check(b) if x[2] == "syntax"}
    false = [n for n in said if not wrong[n]]; missed = sum(w and n not in said for n, w in wrong.items())
print(f"{len(files)} files: {len(syntax)} false faults, {len(other)} other findings; {sum(wrong.values())} broken files, {missed} not noticed, {len(false)} right ones refused")
sys.exit(bool(syntax or false or len(other) > len(files) // 10 or missed > sum(wrong.values()) // 5))
