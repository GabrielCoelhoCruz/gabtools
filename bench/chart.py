#!/usr/bin/env python3
"""Draws the numbers in bench/results: docs/numbers-{light,dark}.svg, docs/numbers.md and docs/index.html.

chart.py [RACE.json]    The race comes from three.py --json, the sizes from sizes.py.
Beside RACE.json, RACE.about.json says when and where it ran, with which Blood and in how many rounds.
"""
import base64, json, re, sys
from html import escape as esc
from pathlib import Path
R = Path(__file__).resolve().parent.parent; D = R/'docs'; B = R/'bench/results'
FILE = Path(sys.argv[1] if len(sys.argv) > 1 else B/'2026-12-29-vps-0.0.25.json'); RACE = json.loads(FILE.read_text())
ABOUT = json.loads(FILE.with_suffix('.about.json').read_text())  # when and where it ran
SIZES = json.loads((B/'2026-12-29-sizes-mac.json').read_text())
SHOWN = json.loads((B/'commands.json').read_text())  # from record.py
TIE = 1.03  # closer than this is level

# job: (my tool, the usual one). Every job of the race has to be in one group.
GROUPS = {
 'Grep': {'search a 36 MB file': ('look', 'ripgrep'), 'search a folder, many hits': ('look', 'ripgrep'), 'search a folder, few hits': ('look', 'ripgrep'), 'search a folder, pattern': ('look', 'ripgrep'), 'search one small file': ('look', 'ripgrep'), 'search 40 small files': ('look', 'ripgrep'), 'search a log for either of two words': ('look', 'ripgrep'), 'find by name': ('files', 'fd')},
 'Tools': {'replace a word': ('gabsed', 'GNU'), 'replace with a pattern': ('gabsed', 'GNU'), 'awk: a field where another fits': ('gabawk', 'mawk'), 'awk: count by a field': ('gabawk', 'mawk'), 'count equal lines, 300 kinds': ('tally', 'GNU'), 'count equal lines, all differ': ('tally', 'GNU'), 'diff, 200,000 lines': ('dif', 'GNU'), 'sort words': ('core', 'GNU'), 'sort a log': ('core', 'GNU'), 'count words': ('core', 'GNU'), 'count lines': ('core', 'GNU'), 'uniq -c': ('core', 'GNU'), 'cut a field': ('core', 'GNU'), 'cat': ('core', 'GNU'), 'last 1,000 lines': ('core', 'GNU'), 'first 10 lines': ('core', 'GNU'), 'sha256': ('core', 'GNU'), 'git summary': ('gitlook', 'git'), 'folder sizes': ('weigh', 'GNU'), 'lines of code by language': ('loc', ''), 'fuzzy filter, 1,000,000 lines': ('pick', 'fzf'), 'color 400 KB of C': ('gabcat', 'bat'), 'color 13 MB of C': ('gabcat', '')},
 'JSON': {'one field of each record': ('gabjq', 'jq'), 'records where it holds': ('gabjq', 'jq'), 'shape of 200,000 records': ('jslook', 'jq'), 'CSV: two columns': ('gabcsv', 'cut'), 'CSV: rows where it holds': ('gabcsv', 'mawk')},
 'SQLite': {'SQLite: group and sum': ('gabsql', 'sqlite3'), 'SQLite: top 20': ('gabsql', 'sqlite3'), 'SQLite: join': ('gabsql', 'sqlite3'), 'SQLite: one row by its key': ('gabsql', 'sqlite3')},
 'Markdown and TOML': {'Markdown to HTML': ('gabmd', 'cmark-gfm'), 'Markdown for a terminal': ('gabmd', ''), 'TOML to JSON': ('gabtoml', 'Python'), 'TOML: change one value': ('gabtoml', '')},
 'Zlib': {'pack a 36 MB log': ('shrink', 'pigz'), 'unpack it': ('shrink', 'pigz')},
 'Floats': {'statistics of a column': ('nums', 'mawk'), 'sort by number': ('core', 'GNU')},
 'Images': {'4000x3000 PNG to a small JPEG': ('img', 'vips')},
 'Small commands': {j: ('core', 'GNU') for j in ('uname', 'stat of one file', 'realpath', 'expr', 'od, 960 bytes', 'xargs, 30 times', 'ls -lR, 3,000 files', 'du, 3,000 files', 'cksum, 50 MB', 'b2sum, 50 MB', 'cmp, two equal files')},
 'System': {'who listens on a port': ('procs', 'ss'), 'find a program by its words': ('procs', 'pgrep'), 'memory in use': ('procs', 'free'), 'uptime and load': ('procs', 'uptime')},
 'Web': {j: ('fetch', 'curl') for j in ('small file over http', 'small file over https', '5 MB over http to a file', '50 MB over http to a file')},
 'Shell': {'shell: start': ('gsh', ''), 'shell: count to 300,000': ('gsh', ''), 'shell: read 20,000 lines': ('gsh', ''), 'shell: start 300 programs': ('gsh', ''), 'shell: 300 pipes': ('gsh', ''), 'shell: 3,000 $(echo)': ('gsh', ''), 'shell: start two programs': ('gsh', ''), 'shell: eval, 5,000 times': ('gsh', ''), 'shell: source, 1,000 times': ('gsh', ''), 'shell: read <(echo), 200 times': ('gsh', ''), 'shell: for over 30,000 words': ('gsh', ''), 'shell: for ((;;))': ('gsh', ''), 'shell: nested loops with break': ('gsh', ''), 'shell: build a 100 KB string': ('gsh', ''), 'shell: s+=text, 50,000 times': ('gsh', ''), 'shell: ${x#} ${x%}': ('gsh', ''), 'shell: ${x//a/b} ${x:1:3}': ('gsh', ''), 'shell: case with patterns': ('gsh', ''), 'shell: [[ == ]] and =~': ('gsh', ''), 'shell: primes below 3,000': ('gsh', ''), 'shell: arrays, 20,000': ('gsh', ''), 'shell: tables, 5,000 keys': ('gsh', ''), 'shell: function calls': ('gsh', ''), 'shell: fib 17': ('gsh', ''), 'shell: echo 30,000 lines': ('gsh', ''), 'shell: printf, four fields': ('gsh', ''), 'shell: $(/bin/true) 100 times': ('gsh', ''), 'shell: $(basename)': ('gsh', ''), 'shell: cat into while read': ('gsh', ''), 'shell: a script with 3,300 functions': ('gsh', ''), 'shell: a script with 20,000 commands': ('gsh', ''), 'shell: its own input from a pipe': ('gsh', '')},
}
FRONT = ['search a 36 MB file', 'find by name', 'replace with a pattern', 'awk: count by a field', 'one field of each record', 'SQLite: join', 'Markdown to HTML', 'sort words', 'search 40 small files', 'shell: count to 300,000']
assert sorted(j for g in GROUPS.values() for j in g) == sorted(RACE), 'GROUPS and the race have different jobs'
NAMES = {'site': 'Blood repo', 'bash': 'bash', 'dash': 'dash'}

def ms(x): return f'{x/1000:.1f} s' if x >= 1000 else f'{x:.0f} ms' if x >= 100 else f'{x:.1f} ms' if x >= 1 else f'{x:.2f} ms'
def mb(x): return f'{x/1e6:.1f} MB' if x >= 1e6 else f'{x/1e3:.0f} KB'
def title(j): j = j.removeprefix('shell: '); return j if j.split()[0] in ('uniq', 'cat', 'sha256', 'uname', 'stat', 'realpath', 'expr', 'od,', 'xargs,', 'ls', 'du,', 'cksum,', 'b2sum,', 'cmp,', 'awk:', 'for', 's+=text,', 'case', 'fib', 'echo', 'eval,', 'source,', 'read', 'printf,') else j[0].upper()+j[1:]
def bars(rows, mine, usual):  # [(name, value, is mine, range)], fastest first
    return sorted(((mine if s == 'mine' else NAMES.get(s, usual), x['median'], s == 'mine', f"{ms(x['min'])} to {ms(x['max'])}" if 'min' in x else '') for s, x in rows.items()), key=lambda b: b[1])
def against(b):  # my place beside the best other: ('faster' | 'level' | 'slower', factor, its name)
    m = next(x[1] for x in b if x[2]); n, o = min(((x[0], x[1]) for x in b if not x[2]), key=lambda x: x[1]); f = max(o/m, m/o)
    return ('level' if f <= TIE else 'faster' if m < o else 'slower'), f, n
def verdict(b): w, f, n = against(b); return f'level with {n}' if w == 'level' else f'{f:.2f}x {w} than {n}'
ALL = {j: bars(RACE[j], *names) for g in GROUPS.values() for j, names in g.items()}
W = [against(b)[0] for b in ALL.values()]
SCORE = f"Fastest in {W.count('faster')} of {len(W)} jobs, level in {W.count('level')}, behind in {W.count('slower')}."

def svg(ink, soft, mine, other):
    out, y0, y = [], 0, [0, 0]
    for i, j in enumerate(FRONT):
        c = i % 2; x = c*402; y0 = y[c]; b = ALL[j]; top = max(v[1] for v in b)
        out.append(f'<text x="{x}" y="{y0+13}" font-size="15" font-weight="600" fill="{ink}">{esc(j[0].upper()+j[1:])}</text>')
        for k, (n, v, me, _) in enumerate(b):
            t = y0+26+k*21; w = max(3, v/top*205); q = min(3, w/2); a = f'fill="{ink}" font-weight="600"' if me else f'fill="{soft}"'
            out.append(f'<text x="{x}" y="{t+11}" font-size="13" {a}>{esc(n)}</text><path fill="{mine if me else other}" d="M{x+82},{t}h{w-q:.1f}a{q:.1f},{q:.1f} 0 0 1 {q:.1f},{q:.1f}v{14-2*q:.1f}a{q:.1f},{q:.1f} 0 0 1 -{q:.1f},{q:.1f}h-{w-q:.1f}z"/><text x="{x+82+w+7:.1f}" y="{t+11}" font-size="13" {a}>{ms(v)}</text>')
        y[c] = y0+26+len(b)*21+22
        if c: y = [max(y)]*2
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 {max(y)-22}" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif">'+''.join(out)+'</svg>\n'

def markdown():
    o = ['# All numbers', '', '<!-- bench/chart.py writes this file. -->', '',
     f'{ABOUT["when"]}, {ABOUT["machine"]}. gabtools by `linux.sh` and the tools of Blood\'s repository are built with Blood {ABOUT["blood"]}. Wall time in ms, the median of {ABOUT["rounds"]} rounds in which the programs took turns, with the output going to a file in memory. The answers were compared, with three limits: of the folder searches only that each found something, of the Markdown pages the number of headings, list items, tables and the like, and git summary, folder sizes, lines of code and Markdown for a terminal not at all, because each tool writes them in its own form. The web server is a small one on the same machine. The jobs of `core`, `procs` and `fetch` are from a second race an hour later, after the last corrections to them. Those of the shells are from 29 December, after `gsh` learned what real bash scripts use, and the server had other work beside them. Jobs of less than a millisecond change places from race to race.', '',
     '- **Blood repo**: the tools in [Blood\'s own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.', '- **Usual**: ripgrep, fd, jq, mawk, fzf, git, pigz, vips, bat, sqlite3, cmark-gfm, Python\'s tomllib and GNU\'s tools, curl, ss and procps.', '',
     'The last column compares with the fastest of the others. Within 3 in 100 counts as level.', '', f'**{SCORE}**', '',
     'Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.', '', 'To repeat it: `bench/three.py --runs 11 --json FILE`, then `bench/chart.py FILE`. With `CONTAINER=1`, and only in a container that is thrown away, it also adds a certificate authority to the system for the https job.', '']
    num = lambda r, s: '-' if s not in r else f"{r[s]['median']:,.{1 if r[s]['median'] >= 1 else 2}f}"
    for g, jobs in GROUPS.items():
        sides = ['mine', 'bash', 'dash'] if g == 'Shell' else ['mine', 'usual', 'site']
        o += [f'## {g}', '', '| Job | gabtools | '+' | '.join({'usual': 'Usual', **NAMES}[s] for s in sides[1:])+' | Against the best other |', '|---|--:|--:|--:|---|']
        o += [f"| {title(j)}, `{t[0]}` | "+' | '.join(num(RACE[j], s) for s in sides)+f' | {verdict(ALL[j])} |' for j, t in jobs.items()]+['']
    o += ['## Size', '', 'The program file on an Apple M5 Pro, only the part for its processor. Shared libraries don\'t count, and most of the usual programs do more.', '', '| Tool | Size | Beside | Its size |', '|---|--:|---|--:|']
    return '\n'.join(o+[f"| `{m}` | {mb(x['mine'])} | `{x['name']}` | {mb(x['usual'])} |" for m, x in SIZES.items()])+'\n'

def card(name, b, show, note):
    top = max(v[1] for v in b)
    return f'<article><h4>{esc(name)}</h4><p class="v">{esc(note)}</p>'+''.join(f'<div class="r{" me" if me else ""}"'+(f' title="{esc(r)}"' if r else '')+f'><span>{esc(n)}</span><i><b style="width:{max(.8, v/top*100):.1f}%"></b></i><em>{show(v)}</em></div>' for n, v, me, r in b)+'</article>'
def page():
    tabs = {g: ('', [card(title(j), ALL[j], ms, verdict(ALL[j])) for j in jobs]) for g, jobs in GROUPS.items()}
    def sized(m, x): b = sorted([(m, x['mine'], True, ''), (x['name'], x['usual'], False, '')], key=lambda b: b[1]); w, f, n = against(b); return card(f"{m} and {x['name']}", b, mb, f'same size as {n}' if w == 'level' else f"{f:.2f}x {'smaller' if w == 'faster' else 'larger'} than {n}")
    tabs['Size'] = ("The program file on an Apple M5 Pro. Shared libraries don't count, and most of the usual programs do more.", [sized(m, x) for m, x in SIZES.items()])
    nav = ''.join(f'<button role="tab" id="t{i}" aria-controls="p{i}">{g}</button>' for i, g in enumerate(tabs))
    body = ''.join(f'<section role="tabpanel" id="p{i}" aria-labelledby="t{i}"><h3>{g}</h3>'+(f'<p class="n">{n}</p>' if n else '')+f'<div class="g">{"".join(c)}</div></section>' for i, (g, (n, c)) in enumerate(tabs.items()))
    jobs = [{'group': g, 'job': title(j), 'tool': t[0], 'verdict': verdict(ALL[j]), 'rows': [[n, v, me, ms(v)] for n, v, me, _ in ALL[j]]} for g, js in GROUPS.items() for j, t in js.items()]
    shown = ''.join(f'<figure><figcaption><code>{esc(c["command"])}</code><span>{esc(c["what"])}</span></figcaption><pre tabindex="0">{esc(c["output"])}</pre></figure>' for c in SHOWN['commands'])
    parts = {'score': SCORE, **{k: esc(str(v)) for k, v in ABOUT.items()}, 'tabs': nav, 'panels': body, 'shown': shown, 'commit': SHOWN['commit'], 'date': SHOWN['date'], 'data': json.dumps(jobs, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')}
    font = lambda m: 'data:font/woff2;base64,'+base64.b64encode((R/'bench/fonts'/m[1]).read_bytes()).decode()
    return re.sub(r'\{\{(\w+)\}\}', lambda m: parts[m[1]], re.sub(r'\{\{font (\S+)\}\}', font, (R/'bench/page.html').read_text()))

D.mkdir(exist_ok=True)
(D/'numbers-light.svg').write_text(svg('#191919', '#666666', '#257de0', '#c2c2be')); (D/'numbers-dark.svg').write_text(svg('#f0f0f0', '#a3a3a3', '#338ced', '#5a5a5a'))
(D/'numbers.md').write_text(markdown()); (D/'index.html').write_text(page())
print(SCORE)
