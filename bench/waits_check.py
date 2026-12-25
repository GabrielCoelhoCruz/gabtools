#!/usr/bin/env python3
"""Compares the tools in `agentstat -w` with a second count in Python: waits_check.py FOLDER, a history that nobody writes to now."""
import json, os, re, subprocess, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
A = os.environ.get('AGENTSTAT') or str(Path(__file__).resolve().parent.parent/'bin/agentstat')
def ms(s): return round(datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp() * 1000)
asked, answered, waits = {}, {}, defaultdict(list)
for f in sorted(Path(sys.argv[1]).rglob('*.jsonl'), key=lambda p: [x.encode() for x in p.parts]):
    for l in open(f, errors='replace'):
        if '"tool_' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        c = d['message'].get('content') if isinstance(d.get('message'), dict) else None
        for b in c if isinstance(c, list) else []:
            if not isinstance(b, dict): continue
            if d['type'] == 'assistant' and b.get('type') == 'tool_use': t = (ms(d['timestamp']), b['name']); asked[b['id']] = min(t, asked.get(b['id'], t))
            if d['type'] == 'user' and b.get('type') == 'tool_result': t = ms(d['timestamp']); i = b['tool_use_id']; answered[i] = min(t, answered.get(i, t))
# Whichever was read first, the earliest answer ends the wait.
for i, (at, name) in asked.items():
    if answered.get(i, 0) >= at: waits[name].append(answered[i] - at)
def tenths(n, unit): return f'{n // unit}.{n % unit * 10 // unit}'
want = {}
for k, v in waits.items(): v.sort(); want[k] = (tenths(sum(v), 3_600_000), str(len(v)), tenths(v[len(v) // 2], 1000), tenths(v[len(v) * 9 // 10], 1000))
out = subprocess.run([A, '-w', '-n', '0', sys.argv[1]], capture_output=True, text=True).stdout.split('WAITED FOR SHELL')[0]
got = {m[5]: m.groups()[:4] for m in re.finditer(r'^ *(\S+) +(\d+) +(\S+) +(\S+)  (.+)$', out, re.M) if m[1] != 'hours'}
bad = {k: (got.get(k), want.get(k)) for k in want.keys() | got.keys() if got.get(k) != want.get(k)}
for k, v in bad.items(): print('DIFFERENT', k, *v)
print(f'{len(want) - len(bad)} of {len(want)} tools agree, {sum(map(len, waits.values()))} calls'); sys.exit(bool(bad))
