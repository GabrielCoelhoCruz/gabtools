# gabtools

Small command line tools for working with coding agents, written in [Blood](https://blood-lang.org).

| Tool | What it does | Instead of |
|---|---|---|
| `look` | Finds text and shows a few lines of each file, or prints line ranges | `grep -rn ... \| head`, `sed -n` |
| `files` | Finds files by name, largest or newest first | `find`, `fd` |
| `tally` | Counts equal lines | `sort \| uniq -c \| sort -rn` |
| `nums` | Sum, mean, median and percentiles of a column | an `awk` script |
| `jslook` | The shape of a JSON or JSONL file: paths, types, counts, an example | `jq` |
| `dif` | Differences between two files | `diff -u` |
| `gitlook` | Branch, changes and last commits in one answer | `git status`, `git diff --stat`, `git log` |
| `ghlook` | A pull request in one answer: failed checks, reviews, open threads, comments | `gh pr view`, `gh pr checks` |
| `procs` | Programs by memory or processor time, and who listens on which port (macOS) | `ps`, `lsof` |
| `weigh` | The largest folders and files | `du` |
| `onbox` | Runs a command for this git checkout on another machine | `rsync` and `ssh` |
| `shrink` | Packs and unpacks gzip files, keeps the original | `gzip` |
| `img` | Size of an image, or a smaller copy | `sips` |
| `fetch` | Gets a page over https | `curl` |
| `core` | `cat head tail wc sort uniq cut tac rev seq sha256 basename dirname` | the macOS ones |
| `gsh` | A small shell that reads the whole script before it runs any of it | `sh` |
| `agentstat` | Counts tool calls, errors and skills in Claude Code history | a script |
| `web/webcount` | A WebAssembly module of 4 KB that counts lines, words and bytes | |

```sh
look useState src               # 5 lines a file, 60 in all, and the full count
look src/app.ts:10-40 b.ts:7    # these lines
ghlook 42                       # or a link; -R owner/repo
procs :3000                     # who listens there
onbox myserver -b dist -- make release
```

Each tool has `--help`.

## Install

`./install.sh` builds the tools and links them into `~/.local/bin`. `web/build.sh` builds the WebAssembly module and needs `brew install lld`.

## Numbers

Apple M5 Pro, 23 December 2026, medians of 5 to 9 runs that took turns, on a machine doing other work. `bench/bench.py` repeats them and compares every answer with another tool's.

### Against the Blood repository's tools and Maria's

Wall time in ms, medians of 9 rounds in which the sides took turns, 24 December 2026, on a 12-core Linux server. All were built with Blood 0.0.20. "Site" is the tools in Blood's own repository, such as `bgrep`, `bsort` and `bjq`. "Maria" is [Maria's tools](https://github.com/maria-rcks). "Usual" is `rg`, `fd`, `jq`, `mawk`, bash and GNU's tools. "Mine before" is gabtools the day before. Every answer was compared.

| Job | Usual | Site | Maria | Mine before | Mine |
|---|---|---|---|---|---|
| search a folder, many hits | 42.1 | 43.1 | 213 | 60.3 | 43.6 |
| search a folder, few hits | 37.4 | 34.2 | 207 | 64.7 | 40.6 |
| search a folder, pattern | 35.2 | 33.2 | 191 | 54.2 | 39.9 |
| search a 45 MB file | 22.2 | 20.7 | 12.7 | 52.4 | 8.9 |
| find by name | 18.3 | 9.8 | 12.7 | 17.6 | 17.5 |
| count equal lines, 300 kinds | 232 | 98.2 | 128 | 35.7 | 12.6 |
| count equal lines, all differ | 750 | 910 | 399 | 1,509 | 209 |
| statistics of a column | 410 | 360 | - | 482 | 66.4 |
| shape of 200,000 records | 15,867 | 2,472 | - | 266 | 242 |
| diff, 200,000 lines | 111 | 13.9 | 33.9 | 32.1 | 15.1 |
| sort words | 329 | 55.7 | 205 | 911 | 85.1 |
| sort a log | 317 | 91.0 | 256 | 1,702 | 109 |
| sort by number | 415 | 56.4 | 255 | 1,152 | 93.3 |
| count words | 62.8 | 9.8 | 11.9 | 66.4 | 11.5 |
| count lines | 10.1 | 8.0 | 9.1 | 15.6 | 7.5 |
| uniq -c | 127 | - | 75.6 | 91.8 | 38.6 |
| cut a field | 97.6 | - | 45.1 | 106 | 31.2 |
| cat | 69.2 | - | 61.4 | 100 | 72.9 |
| last 1,000 lines | 1.1 | - | 0.6 | 1.3 | 1.1 |
| first 10 lines | 1.1 | - | 0.6 | 1.1 | 1.0 |
| sha256 | 38.4 | 32.9 | 34.2 | 56.7 | 37.2 |
| git summary | 26.9 | - | 30.0 | 21.8 | 21.9 |
| folder sizes | 114 | 30.1 | - | 53.7 | 41.9 |
| shell: start | 2.8 | - | 1.3 | 1.3 | 1.6 |
| shell: count to 300,000 | 1,255 | - | 84.9 | 430 | 118 |
| shell: read 20,000 lines | 152 | - | 11.4 | 182 | 20.6 |
| shell: start 300 programs | 385 | - | 301 | 310 | 309 |
| shell: 300 pipes | 537 | - | 332 | 341 | 337 |
| shell: 3,000 $(echo) | 2,289 | - | 3.6 | 278 | 5.4 |

Many of these run on all cores, so they use more processor time than a tool on one core. `bench/results` has both times and the range. Maria's tools start faster because they are linked without a C library to load, which macOS doesn't allow. `bsort` stays ahead at sorting. Maria's tools don't run on macOS, so this race needs Linux: `bench/three.py`.

### On a Mac

Apple M5 Pro, medians of 5, on a busy machine (load 33 to 48):

| Job | Usual | Before | Now |
|---|---|---|---|
| `core sort`, 1M lines | 352 ms | 382 ms | 29 ms |
| `core sort -n`, 1M lines | 1,050 ms | 549 ms | 39 ms |
| `core wc`, 1M lines | 42 ms | 27 ms | 8 ms |
| `tally`, 1M different lines | | 459 ms | 75 ms |
| `nums`, 1M rows | | 259 ms | 34 ms |
| `look import ~/code` | 147 ms (`rg`) | 178 ms | 137 ms |
| `files '*.ts' ~/code` | 43 ms (`fd`) | 51 ms | 36 ms |
| `weigh ~/code` | | 149 ms | 117 ms |
| `gsh`, count to 100,000 | 485 ms (bash) | 137 ms | 40 ms |
| `gsh`, 1,000 `$(echo)` | 1,174 ms (bash) | 250 ms | 11 ms |


## Known differences

- `look` counts matching lines, leaves out binary files, and follows `.gitignore`. `-a` searches everything but binary files.
- `tally` compares whole lines. `uniq` stops at a zero byte.

- `core` refuses options it doesn't know. `bench/core_check.py` makes random calls beside the macOS tools. `cut` and `uniq` end a last line that the file leaves open, as GNU's do.
- `gsh` refuses functions, `case`, `<<`, `&`, arrays, `[[ ]]`, `{a,b}` and `${x%y}` before it runs anything. `bench/gsh_check.py` compares it with bash. Don't use it as `/bin/sh`.
- `fetch` uses Blood's own TLS, which nobody has audited, and the certificate list in `/etc/ssl/cert.pem`. Don't send secrets with it.
- `onbox` keeps files with names like `.env` or `*.pem` here. It goes by the name only. A file deleted here stays on the other machine.
- `procs` can't see processes of other users.

## Work on it

`blood test && blood check && blood lint`, then `bench/core_check.py` (again with `BIG=80000` for the parallel code), `bench/gsh_check.py` and `bench/tree_check.py FOLDER`. `lib/lines` reads, splits and sorts large texts on all cores. `lib/tree` lists folders.
