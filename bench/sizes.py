#!/usr/bin/env python3
"""Writes the size in bytes of each tool and of the program it stands in for: sizes.py FILE. On macOS, only the part for this processor counts."""
import json, os, platform, re, shutil, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
def size(p):
    p = os.path.realpath(p)
    if platform.system() == 'Darwin':
        o = subprocess.run(['lipo', '-detailed_info', p], capture_output=True, text=True).stdout
        m = re.search(r'architecture arm64e?\n(?:.*\n)*?\s+size (\d+)', o)
        if m: return int(m[1])
    return os.path.getsize(p)
pairs = {'look': 'rg', 'files': 'fd', 'gsh': 'bash', 'dif': 'diff', 'weigh': 'du', 'shrink': 'gzip', 'fetch': 'curl', 'gabjq': 'jq', 'gabsed': 'sed', 'gabawk': 'awk', 'pick': 'fzf', 'gabcat': 'bat', 'gabsql': 'sqlite3'}
Path(sys.argv[1]).write_text(json.dumps({m: {'mine': size(R/'bin'/m), 'usual': size(shutil.which(u)), 'name': u} for m, u in pairs.items() if shutil.which(u)}, indent=1)+'\n')
