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

| Job | Before | gabtools |
|---|---|---|
| Count 1M lines with few different ones | 678 ms | 31 ms |
| Count 500,000 lines, all different | 169 ms | 128 ms |
| Read 920 MB of transcripts | 372 ms (agentstat 0.1) | 74 ms |
| Output of a search for `import` in `~/code` | 26 MB (`rg -n`) | 7 KB |

Wall time of the usual tool and of gabtools, from `bench/check.py` and `bench/check2.py`. The machine was very busy (load 45 to 100), so take these as rough:

| Job | Usual | gabtools |
|---|---|---|
| `shrink` a 20 MB log | 7,092 ms | 1,815 ms |
| `jslook`, 200,000 records (`jq` lists every record's paths) | 36,305 ms | 1,596 ms |
| `weigh` `~/code` | 3,031 ms | 324 ms |
| `dif`, 200,000 lines | 168 ms | 20 ms |
| `fetch`, 2 KB | 193 ms | 88 ms |
| `img`, 4000x3000 PNG to JPEG | 1,981 ms | 1,624 ms |
| `nums`, 700,000 rows | 3,829 ms | 3,328 ms |
| `gitlook` | 1,255 ms | 1,374 ms |
| `files '*.ts'` | 45 ms (`fd`) | 73 ms |
| `ghlook`, one pull request | 3,705 ms (three `gh` calls) | 746 ms |

Processor time, which the load changes less:

| Job | Usual | gabtools |
|---|---|---|
| `procs` | 103 ms | 13 ms |
| `procs :` | 101 ms | 23 ms |
| `core sha256`, 15 MB | 91 ms | 18 ms |
| `core cut -f` | 226 ms | 50 ms |
| `core uniq -c` | 183 ms | 47 ms |
| `core sort -n` | 1,013 ms | 615 ms |
| `core sort` | 589 ms | 539 ms |
| `core cat`, `head`, `tail`, `wc` | | about the same |
| `gsh`, count to 30,000 | 150 ms (bash 3.2) | 30 ms |
| `gsh`, 1,000 `$(echo)` | 1,809 ms | 394 ms |
| `gsh`, start 200 programs | 840 ms | 441 ms |
| `gsh`, read 20,000 lines | 125 ms | 113 ms |
| `gsh`, start and print | 4.4 ms | 4.7 ms |

`look` isn't faster than ripgrep. It took 138 to 176 ms where `rg -n` took 106 to 134 ms. It saves what the reader has to read.

## Known differences

- `look` counts matching lines, leaves out binary files, and follows `.gitignore`. `-a` searches everything but binary files.
- `tally` compares whole lines. `uniq` stops at a zero byte.

- `core` refuses options it doesn't know. `bench/core_check.py` makes random calls beside the macOS tools. `cut` and `uniq` end a last line that the file leaves open, as GNU's do.
- `gsh` refuses functions, `case`, `<<`, `&`, arrays, `[[ ]]`, `{a,b}` and `${x%y}` before it runs anything. `bench/gsh_check.py` compares it with bash. Don't use it as `/bin/sh`.
- `fetch` uses Blood's own TLS, which nobody has audited, and the certificate list in `/etc/ssl/cert.pem`. Don't send secrets with it.
- `onbox` keeps files with names like `.env` or `*.pem` here. It goes by the name only. A file deleted here stays on the other machine.
- `procs` can't see processes of other users.

## Work on it

`blood test && blood check && blood lint`, then the scripts in `bench/`.
