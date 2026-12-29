# All numbers

<!-- bench/chart.py writes this file. -->

28 and 29 December 2026, a virtual server with 12 processors of an AMD EPYC (Genoa) and Debian 13 in a container. gabtools by `linux.sh` and the tools of Blood's repository are built with Blood 0.0.25, Maria's by their own scripts with Blood 0.0.22. Wall time in ms, the median of 11 rounds in which the programs took turns, with the output going to a file in memory. The answers were compared, with three limits: of the folder searches only that each found something, of the Markdown pages the number of headings, list items, tables and the like, and git summary, folder sizes, lines of code and Markdown for a terminal not at all, because each tool writes them in its own form. The web server is a small one on the same machine. The jobs of `core`, `procs` and `fetch` are from a second race an hour later, after the last corrections to them. Those of the shells are from 29 December, after `gsh` learned what real bash scripts use, and the server had other work beside them. Jobs of less than a millisecond change places from race to race.

- **Blood repo**: the tools in [Blood's own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.
- **Maria**: [Maria's tools](https://github.com/maria-rcks), in their versions of the same day. What they don't know themselves they pass on to the usual tool. In the git summary that was `status`; `diff` and `log` were their own.
- **Usual**: ripgrep, fd, jq, mawk, fzf, git, pigz, vips, bat, sqlite3, cmark-gfm, Python's tomllib and GNU's tools, curl, ss and procps.

The last column compares with the fastest of the others. Within 3 in 100 counts as level.

**Fastest in 77 of 100 jobs, level in 9, behind in 14.**

Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.

To repeat it: `bench/three.py --runs 11 --json FILE`, then `bench/chart.py FILE`. With `CONTAINER=1`, and only in a container that is thrown away, it also adds a certificate authority to the system for the https job.

## Grep

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Search a 36 MB file, `look` | 5.2 | 17.8 | 12.8 | 9.8 | 1.89x faster than Maria |
| Search a folder, many hits, `look` | 19.7 | 29.8 | 24.3 | 24.6 | 1.23x faster than Blood repo |
| Search a folder, few hits, `look` | 20.2 | 31.0 | 26.4 | 22.7 | 1.12x faster than Maria |
| Search a folder, pattern, `look` | 18.3 | 29.9 | 30.1 | 24.9 | 1.36x faster than Maria |
| Search one small file, `look` | 0.59 | 3.3 | 1.8 | 0.79 | 1.34x faster than Maria |
| Search 40 small files, `look` | 1.2 | 7.0 | 4.5 | 1.3 | 1.09x faster than Maria |
| Search a log for either of two words, `look` | 5.9 | 18.4 | 12.9 | 8.0 | 1.34x faster than Maria |
| Find by name, `files` | 5.4 | 12.5 | 7.5 | 5.2 | 1.03x slower than Maria |

## Tools

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Replace a word, `gabsed` | 30.0 | 151.6 | 34.6 | 34.3 | 1.14x faster than Maria |
| Replace with a pattern, `gabsed` | 34.9 | 882.2 | 117.5 | 90.3 | 2.59x faster than Maria |
| awk: a field where another fits, `gabawk` | 13.5 | 101.9 | 60.6 | - | 4.48x faster than Blood repo |
| awk: count by a field, `gabawk` | 17.1 | 128.2 | 121.5 | - | 7.11x faster than Blood repo |
| Count equal lines, 300 kinds, `tally` | 8.4 | 168.2 | 77.9 | 97.0 | 9.27x faster than Blood repo |
| Count equal lines, all differ, `tally` | 110.6 | 510.7 | 709.3 | 188.4 | 1.70x faster than Maria |
| Diff, 200,000 lines, `dif` | 10.3 | 78.2 | 11.3 | 16.1 | 1.09x faster than Blood repo |
| Sort words, `core` | 26.3 | 186.2 | 35.7 | 100.2 | 1.36x faster than Blood repo |
| Sort a log, `core` | 41.9 | 202.2 | 53.8 | 151.2 | 1.28x faster than Blood repo |
| Count words, `core` | 4.7 | 53.8 | 6.6 | 9.6 | 1.39x faster than Blood repo |
| Count lines, `core` | 4.3 | 9.4 | 5.9 | 8.0 | 1.37x faster than Blood repo |
| uniq -c, `core` | 23.3 | 104.2 | - | 45.6 | 1.96x faster than Maria |
| Cut a field, `core` | 19.9 | 90.7 | - | 29.6 | 1.49x faster than Maria |
| cat, `core` | 23.3 | 26.3 | - | 25.4 | 1.09x faster than Maria |
| Last 1,000 lines, `core` | 0.60 | 1.3 | - | 0.68 | 1.13x faster than Maria |
| First 10 lines, `core` | 0.44 | 1.1 | - | 0.44 | level with Maria |
| sha256, `core` | 25.1 | 32.4 | 27.8 | 23.8 | 1.06x slower than Maria |
| Git summary, `gitlook` | 16.7 | 23.9 | - | 24.2 | 1.43x faster than git |
| Folder sizes, `weigh` | 6.0 | 55.4 | 7.6 | - | 1.26x faster than Blood repo |
| Lines of code by language, `loc` | 25.8 | - | 33.5 | - | 1.30x faster than Blood repo |
| Fuzzy filter, 1,000,000 lines, `pick` | 10.7 | 176.3 | 17.0 | - | 1.58x faster than Blood repo |
| Color 400 KB of C, `gabcat` | 3.1 | 552.3 | 4.7 | - | 1.52x faster than Blood repo |
| Color 13 MB of C, `gabcat` | 38.1 | - | 100.1 | - | 2.63x faster than Blood repo |

## JSON

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| One field of each record, `gabjq` | 15.6 | 383.6 | 39.1 | 14.2 | 1.09x slower than Maria |
| Records where it holds, `gabjq` | 26.9 | 628.9 | 266.3 | 251.3 | 9.36x faster than Maria |
| Shape of 200,000 records, `jslook` | 14.6 | 12,768.1 | 2,078.9 | - | 142.78x faster than Blood repo |
| CSV: two columns, `gabcsv` | 26.0 | 95.0 | 46.5 | - | 1.79x faster than Blood repo |
| CSV: rows where it holds, `gabcsv` | 21.5 | 293.7 | 49.6 | - | 2.30x faster than Blood repo |

## SQLite

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| SQLite: group and sum, `gabsql` | 34.2 | 588.8 | 197.8 | - | 5.78x faster than Blood repo |
| SQLite: top 20, `gabsql` | 28.3 | 129.9 | 94.6 | - | 3.34x faster than Blood repo |
| SQLite: join, `gabsql` | 68.0 | 1,256.7 | 991.2 | - | 14.58x faster than Blood repo |
| SQLite: one row by its key, `gabsql` | 1.3 | 3.1 | 2.3 | - | 1.84x faster than Blood repo |

## Markdown and TOML

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Markdown to HTML, `gabmd` | 44.6 | 661.4 | 121.2 | - | 2.72x faster than Blood repo |
| Markdown for a terminal, `gabmd` | 55.5 | - | 187.6 | - | 3.38x faster than Blood repo |
| TOML to JSON, `gabtoml` | 35.8 | 3,564.7 | 74.6 | - | 2.08x faster than Blood repo |
| TOML: change one value, `gabtoml` | 33.9 | - | 60.3 | - | 1.78x faster than Blood repo |

## Zlib

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Pack a 36 MB log, `shrink` | 57.0 | 85.9 | - | - | 1.51x faster than pigz |
| Unpack it, `shrink` | 42.5 | 82.5 | - | - | 1.94x faster than pigz |

## Floats

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Statistics of a column, `nums` | 36.9 | 344.2 | 289.6 | - | 7.85x faster than Blood repo |
| Sort by number, `core` | 30.8 | 280.8 | 39.0 | 182.7 | 1.27x faster than Blood repo |

## Images

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| 4000x3000 PNG to a small JPEG, `img` | 176.1 | 336.1 | - | - | 1.91x faster than vips |

## Small commands

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| uname, `core` | 0.49 | 1.1 | - | 0.40 | 1.22x slower than Maria |
| stat of one file, `core` | 0.52 | 1.6 | - | 0.50 | 1.04x slower than Maria |
| realpath, `core` | 0.57 | 1.3 | - | 0.53 | 1.08x slower than Maria |
| expr, `core` | 0.40 | 1.1 | - | 0.45 | 1.12x faster than Maria |
| od, 960 bytes, `core` | 0.59 | 1.4 | - | 0.66 | 1.12x faster than Maria |
| xargs, 30 times, `core` | 35.2 | 47.9 | - | 36.9 | 1.05x faster than Maria |
| ls -lR, 3,000 files, `core` | 17.2 | 23.2 | - | 22.2 | 1.29x faster than Maria |
| du, 3,000 files, `core` | 9.9 | 10.9 | - | 10.1 | level with Maria |
| cksum, 50 MB, `core` | 11.5 | 16.0 | - | 41.4 | 1.39x faster than GNU |
| b2sum, 50 MB, `core` | 54.2 | 80.8 | - | 52.5 | 1.03x slower than Maria |
| cmp, two equal files, `core` | 19.8 | 34.3 | - | 27.2 | 1.37x faster than Maria |

## System

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Who listens on a port, `procs` | 4.1 | 22.5 | - | 4.0 | level with Maria |
| Find a program by its words, `procs` | 5.2 | 24.3 | - | 3.2 | 1.65x slower than Maria |
| Memory in use, `procs` | 0.58 | 2.0 | - | 0.57 | level with Maria |
| Uptime and load, `procs` | 1.2 | 2.5 | - | 0.84 | 1.48x slower than Maria |

## Web

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Small file over http, `fetch` | 2.5 | 13.1 | - | 2.6 | level with Maria |
| Small file over https, `fetch` | 4.7 | 23.6 | - | 4.1 | 1.15x slower than Maria |
| 5 MB over http to a file, `fetch` | 7.4 | 16.4 | - | 8.1 | 1.10x faster than Maria |
| 50 MB over http to a file, `fetch` | 50.7 | 68.1 | - | 50.5 | level with Maria |

## Shell

| Job | gabtools | bash | dash | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Start, `gsh` | 0.39 | 1.4 | 0.80 | 0.52 | 1.33x faster than Maria |
| Count to 300,000, `gsh` | 17.0 | 925.5 | 319.9 | 55.9 | 3.29x faster than Maria |
| read 20,000 lines, `gsh` | 5.5 | 109.8 | 143.9 | 6.5 | 1.18x faster than Maria |
| Start 300 programs, `gsh` | 245.3 | 332.1 | 232.5 | 225.3 | 1.09x slower than Maria |
| 300 pipes, `gsh` | 262.2 | 413.8 | 349.2 | 259.8 | level with Maria |
| 3,000 $(echo), `gsh` | 2.9 | 1,717.7 | 953.5 | 3.5 | 1.22x faster than Maria |
| Start two programs, `gsh` | 2.0 | 3.9 | 2.6 | 2.4 | 1.16x faster than Maria |
| eval, 5,000 times, `gsh` | 10.7 | 32.6 | 10.9 | 7.9 | 1.35x slower than Maria |
| source, 1,000 times, `gsh` | 10.6 | 13.9 | 10.1 | 9.3 | 1.14x slower than Maria |
| read <(echo), 200 times, `gsh` | 39.0 | 74.8 | - | 42.7 | 1.10x faster than Maria |
| for over 30,000 words, `gsh` | 5.2 | 46.6 | 14.0 | 5.6 | 1.08x faster than Maria |
| for ((;;)), `gsh` | 2.5 | 45.7 | - | 3.8 | 1.50x faster than Maria |
| Nested loops with break, `gsh` | 2.8 | 95.0 | 30.9 | 6.9 | 2.45x faster than Maria |
| Build a 100 KB string, `gsh` | 1.9 | 3,362.4 | 746.4 | 3.9 | 2.04x faster than Maria |
| s+=text, 50,000 times, `gsh` | 5.0 | 103.6 | - | 6.9 | 1.38x faster than Maria |
| ${x#} ${x%}, `gsh` | 3.3 | 87.4 | 29.1 | 7.0 | 2.13x faster than Maria |
| ${x//a/b} ${x:1:3}, `gsh` | 5.8 | 58.8 | - | 7.4 | 1.27x faster than Maria |
| case with patterns, `gsh` | 5.4 | 81.8 | 31.0 | 7.8 | 1.46x faster than Maria |
| [[ == ]] and =~, `gsh` | 4.8 | 74.9 | - | 6.4 | 1.33x faster than Maria |
| Primes below 3,000, `gsh` | 4.1 | 50.7 | - | 4.0 | level with Maria |
| Arrays, 20,000, `gsh` | 8.2 | 90.5 | - | 11.0 | 1.33x faster than Maria |
| Tables, 5,000 keys, `gsh` | 2.6 | 26.5 | - | 3.2 | 1.24x faster than Maria |
| Function calls, `gsh` | 5.2 | 122.7 | 34.4 | 9.1 | 1.74x faster than Maria |
| fib 17, `gsh` | 3.5 | 52.6 | - | 4.1 | 1.16x faster than Maria |
| echo 30,000 lines, `gsh` | 44.3 | 167.6 | 83.6 | 49.8 | 1.12x faster than Maria |
| printf, four fields, `gsh` | 16.3 | 68.5 | 33.5 | 21.1 | 1.29x faster than Maria |
| $(/bin/true) 100 times, `gsh` | 80.0 | 119.1 | 95.5 | 70.2 | 1.14x slower than Maria |
| $(basename), `gsh` | 81.0 | 120.4 | 99.7 | 86.5 | 1.07x faster than Maria |
| cat into while read, `gsh` | 7.8 | 246.7 | 187.0 | 10.8 | 1.39x faster than Maria |
| A script with 3,300 functions, `gsh` | 5.5 | 25.2 | 8.6 | 7.1 | 1.28x faster than Maria |
| A script with 20,000 commands, `gsh` | 5.2 | 24.5 | 8.2 | 5.1 | level with Maria |
| Its own input from a pipe, `gsh` | 8.7 | 275.2 | 201.3 | 10.3 | 1.18x faster than Maria |

## Size

The program file on an Apple M5 Pro, only the part for its processor. Shared libraries don't count, and most of the usual programs do more.

| Tool | Size | Beside | Its size |
|---|--:|---|--:|
| `look` | 1.7 MB | `rg` | 6.6 MB |
| `files` | 1.2 MB | `fd` | 3.0 MB |
| `gsh` | 2.1 MB | `bash` | 668 KB |
| `dif` | 1.4 MB | `diff` | 122 KB |
| `weigh` | 1.1 MB | `du` | 70 KB |
| `shrink` | 1.1 MB | `gzip` | 89 KB |
| `fetch` | 767 KB | `curl` | 273 KB |
| `gabjq` | 2.0 MB | `jq` | 734 KB |
| `gabsed` | 1.3 MB | `sed` | 88 KB |
| `gabawk` | 1.6 MB | `awk` | 154 KB |
| `pick` | 934 KB | `fzf` | 5.6 MB |
| `gabcat` | 1.1 MB | `bat` | 6.4 MB |
| `gabsql` | 1.4 MB | `sqlite3` | 1.6 MB |
