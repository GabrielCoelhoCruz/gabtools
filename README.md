# gabtools

Small command line tools for working with coding agents, written in [Blood](https://blood-lang.org).

| Tool | What it does | Instead of |
|---|---|---|
| `look` | Finds text and shows a few lines of each file, or prints line ranges | `grep -rn ... \| head \| cut`, `sed -n` |
| `tally` | Counts equal lines | `sort \| uniq -c \| sort -rn` |
| `agentstat` | Counts tool calls, errors and skills in Claude Code history | a script |

```sh
look useState src               # 5 lines a file, 60 in all, and the full count
look src/app.ts:10-40 b.ts:7    # these lines
git log --format=%an | tally -n 5
agentstat --top 20
```

## Install

`./install.sh` builds the tools and links them into `~/.local/bin`.

## Numbers

Apple M5 Pro, 23 December 2026, medians of 5 to 9 runs that took turns, on a machine doing other work. `bench/bench.py` repeats them and compares every answer with another tool's.

| Job | Before | gabtools |
|---|---|---|
| Count 1M lines with few different ones | 678 ms | 31 ms |
| Count 500,000 lines, all different | 169 ms | 128 ms |
| Read 920 MB of transcripts | 372 ms (agentstat 0.1) | 74 ms |
| Output of a search for `import` in `~/code` | 26 MB (`rg -n`) | 7 KB |

`look` isn't faster than ripgrep. It took 138 to 176 ms where `rg -n` took 106 to 134 ms. It saves what the reader has to read.

## Known differences

- `look` counts matching lines, leaves out binary files, and follows `.gitignore`. `-a` searches everything but binary files.
- `tally` compares whole lines. `uniq` stops at a zero byte.

## Work on it

`blood test && blood check && blood lint`, then `python3 bench/bench.py`.
