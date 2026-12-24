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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" width="760" alt="Bars for eight jobs. gabtools is fastest at searching a 45 MB file, 8.9 ms beside 22.2 ms for ripgrep, at statistics of a column, the shape of 200,000 records and counting equal lines. The Blood repository's tools are faster at searching a folder, diff and sorting, and Maria's shell is faster at counting to 300,000.">
</picture>

Fastest in 9 of 29 jobs, level in 1, behind in 19. [All numbers](docs/numbers.md), or open `docs/index.html` in a browser.

A Linux server with 12 cores, 24 December 2026. "Blood repo" is the tools in Blood's own repository, such as `bgrep` and `bsort`. "Maria" is [Maria's tools](https://github.com/maria-rcks), which don't run on macOS. They start faster because they are linked without a C library to load, which macOS doesn't allow. Many of the gabtools jobs run on all cores, so they use more processor time than a tool on one core.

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

`blood test && blood check && blood lint`, then `bench/core_check.py` (again with `BIG=80000` for the parallel code), `bench/gsh_check.py` and `bench/tree_check.py FOLDER`. `lib/lines` reads, splits and sorts large texts on all cores. `lib/tree` lists folders. `bench/three.py --json FILE` runs the race on Linux, and `bench/chart.py FILE` draws the charts and pages in `docs` from it.
