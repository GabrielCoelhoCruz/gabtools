# All numbers

<!-- bench/chart.py writes this file. -->

31 December 2026, a virtual server with 12 processors of an AMD EPYC (Genoa) and Debian 13 in a container. gabtools by `linux.sh` and the tools of Blood's repository are built with Blood 0.0.26. Wall time in ms, the median of 11 rounds in which the programs took turns, with the output going to a file in memory. The answers were compared, with three limits: of the folder searches only that each found something, of the Markdown pages the number of headings, list items, tables and the like, and git summary, folder sizes, lines of code and Markdown for a terminal not at all, because each tool writes them in its own form. The web server is a small one on the same machine. The race stopped whenever other programs on the server took more than 2 of its processors, and went on later with the job it had stopped at. The server had been up for two days and had hardly any large pieces of free memory left, which most likely slows programs that ask for a lot at once. The two jobs behind are of that kind, and builds of these tools from two days earlier took as long as the new ones that day. Jobs of less than a millisecond change places from race to race.

- **Blood repo**: the tools in [Blood's own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.
- **Usual**: ripgrep, fd, jq, mawk, fzf, git, pigz, vips, bat, sqlite3, cmark-gfm, Python's tomllib and GNU's tools, curl, ss and procps.

The last column compares with the fastest of the others. Within 3 in 100 counts as level.

**Fastest in 96 of 100 jobs, level in 2, behind in 2.**

Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.

To repeat it: `bench/three.py --runs 11 --json FILE`, then `bench/chart.py FILE`. With `CONTAINER=1`, and only in a container that is thrown away, it also adds a certificate authority to the system for the https job.

## Grep

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Search a 36 MB file, `look` | 5.1 | 16.5 | 13.2 | 2.57x faster than Blood repo |
| Search a folder, many hits, `look` | 19.0 | 26.6 | 20.4 | 1.08x faster than Blood repo |
| Search a folder, few hits, `look` | 16.4 | 25.6 | 22.3 | 1.36x faster than Blood repo |
| Search a folder, pattern, `look` | 17.1 | 26.6 | 24.1 | 1.41x faster than Blood repo |
| Search one small file, `look` | 0.62 | 3.3 | 2.0 | 3.24x faster than Blood repo |
| Search 40 small files, `look` | 1.2 | 6.6 | 4.0 | 3.49x faster than Blood repo |
| Search a log for either of two words, `look` | 5.7 | 19.0 | 11.8 | 2.06x faster than Blood repo |
| Find by name, `files` | 4.7 | 10.5 | 5.8 | 1.23x faster than Blood repo |

## Tools

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Replace a word, `gabsed` | 31.7 | 154.6 | 36.5 | 1.15x faster than Blood repo |
| Replace with a pattern, `gabsed` | 37.1 | 862.9 | 133.7 | 3.60x faster than Blood repo |
| awk: a field where another fits, `gabawk` | 12.5 | 102.3 | 64.3 | 5.14x faster than Blood repo |
| awk: count by a field, `gabawk` | 16.6 | 131.6 | 124.4 | 7.48x faster than Blood repo |
| Count equal lines, 300 kinds, `tally` | 7.5 | 194.4 | 71.5 | 9.58x faster than Blood repo |
| Count equal lines, all differ, `tally` | 309.0 | 542.9 | 666.0 | 1.76x faster than GNU |
| Diff, 200,000 lines, `dif` | 9.5 | 77.0 | 11.1 | 1.17x faster than Blood repo |
| Sort words, `core` | 23.3 | 229.6 | 35.2 | 1.51x faster than Blood repo |
| Sort a log, `core` | 37.5 | 207.6 | 49.4 | 1.32x faster than Blood repo |
| Count words, `core` | 4.3 | 45.4 | 5.4 | 1.25x faster than Blood repo |
| Count lines, `core` | 3.5 | 9.1 | 6.0 | 1.70x faster than Blood repo |
| uniq -c, `core` | 19.2 | 88.6 | - | 4.61x faster than GNU |
| Cut a field, `core` | 16.6 | 74.2 | - | 4.48x faster than GNU |
| cat, `core` | 23.3 | 25.9 | - | 1.11x faster than GNU |
| Last 1,000 lines, `core` | 0.47 | 0.97 | - | 2.06x faster than GNU |
| First 10 lines, `core` | 0.34 | 0.75 | - | 2.21x faster than GNU |
| sha256, `core` | 24.3 | 31.4 | 27.6 | 1.13x faster than Blood repo |
| Git summary, `gitlook` | 16.8 | 22.5 | - | 1.34x faster than git |
| Folder sizes, `weigh` | 5.7 | 50.0 | 7.1 | 1.25x faster than Blood repo |
| Lines of code by language, `loc` | 21.7 | - | 32.4 | 1.49x faster than Blood repo |
| Fuzzy filter, 1,000,000 lines, `pick` | 9.6 | 173.5 | 23.7 | 2.47x faster than Blood repo |
| Color 400 KB of C, `gabcat` | 3.0 | 551.8 | 4.5 | 1.48x faster than Blood repo |
| Color 13 MB of C, `gabcat` | 40.2 | - | 93.3 | 2.32x faster than Blood repo |

## JSON

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| One field of each record, `gabjq` | 10.6 | 367.2 | 34.9 | 3.29x faster than Blood repo |
| Records where it holds, `gabjq` | 21.9 | 570.9 | 251.6 | 11.46x faster than Blood repo |
| Shape of 200,000 records, `jslook` | 13.4 | 11,851.0 | 2,024.9 | 150.66x faster than Blood repo |
| CSV: two columns, `gabcsv` | 22.1 | 87.4 | 41.5 | 1.88x faster than Blood repo |
| CSV: rows where it holds, `gabcsv` | 22.3 | 290.9 | 47.2 | 2.12x faster than Blood repo |

## SQLite

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| SQLite: group and sum, `gabsql` | 35.8 | 579.5 | 185.6 | 5.18x faster than Blood repo |
| SQLite: top 20, `gabsql` | 29.7 | 125.3 | 94.0 | 3.17x faster than Blood repo |
| SQLite: join, `gabsql` | 64.0 | 1,158.2 | 886.5 | 13.85x faster than Blood repo |
| SQLite: one row by its key, `gabsql` | 0.91 | 2.6 | 1.9 | 2.12x faster than Blood repo |

## Markdown and TOML

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Markdown to HTML, `gabmd` | 39.7 | 946.6 | 121.3 | 3.05x faster than Blood repo |
| Markdown for a terminal, `gabmd` | 47.5 | - | 169.3 | 3.56x faster than Blood repo |
| TOML to JSON, `gabtoml` | 62.6 | 3,379.9 | 97.9 | 1.57x faster than Blood repo |
| TOML: change one value, `gabtoml` | 99.2 | - | 80.5 | 1.23x slower than Blood repo |

## Zlib

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Pack a 36 MB log, `shrink` | 57.6 | 93.3 | - | 1.62x faster than pigz |
| Unpack it, `shrink` | 40.5 | 74.2 | - | 1.83x faster than pigz |

## Floats

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Statistics of a column, `nums` | 68.2 | 325.0 | 294.8 | 4.32x faster than Blood repo |
| Sort by number, `core` | 28.6 | 304.1 | 37.9 | 1.32x faster than Blood repo |

## Images

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| 4000x3000 PNG to a small JPEG, `img` | 376.1 | 297.1 | - | 1.27x slower than vips |

## Small commands

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| uname, `core` | 0.47 | 0.98 | - | 2.09x faster than GNU |
| stat of one file, `core` | 0.43 | 1.2 | - | 2.84x faster than GNU |
| realpath, `core` | 0.44 | 1.0 | - | 2.36x faster than GNU |
| expr, `core` | 0.45 | 1.2 | - | 2.60x faster than GNU |
| od, 960 bytes, `core` | 0.53 | 1.2 | - | 2.21x faster than GNU |
| xargs, 30 times, `core` | 27.4 | 34.1 | - | 1.24x faster than GNU |
| ls -lR, 3,000 files, `core` | 13.3 | 16.1 | - | 1.21x faster than GNU |
| du, 3,000 files, `core` | 7.8 | 7.9 | - | level with GNU |
| cksum, 50 MB, `core` | 8.2 | 13.9 | - | 1.71x faster than GNU |
| b2sum, 50 MB, `core` | 50.0 | 72.0 | - | 1.44x faster than GNU |
| cmp, two equal files, `core` | 17.8 | 31.6 | - | 1.78x faster than GNU |

## System

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Who listens on a port, `procs` | 3.9 | 21.8 | - | 5.66x faster than ss |
| Find a program by its words, `procs` | 4.1 | 21.1 | - | 5.09x faster than pgrep |
| Memory in use, `procs` | 0.42 | 1.2 | - | 2.93x faster than free |
| Uptime and load, `procs` | 0.60 | 1.2 | - | 2.07x faster than uptime |

## Web

| Job | gabtools | Usual | Blood repo | Against the best other |
|---|--:|--:|--:|---|
| Small file over http, `fetch` | 1.6 | 9.8 | - | 6.35x faster than curl |
| Small file over https, `fetch` | 3.8 | 21.8 | - | 5.70x faster than curl |
| 5 MB over http to a file, `fetch` | 6.3 | 15.5 | - | 2.46x faster than curl |
| 50 MB over http to a file, `fetch` | 43.7 | 58.0 | - | 1.33x faster than curl |

## Shell

| Job | gabtools | bash | dash | Against the best other |
|---|--:|--:|--:|---|
| Start, `gsh` | 0.45 | 1.6 | 0.97 | 2.16x faster than dash |
| Count to 300,000, `gsh` | 13.8 | 781.5 | 317.9 | 23.05x faster than dash |
| read 20,000 lines, `gsh` | 4.7 | 98.6 | 129.6 | 20.85x faster than bash |
| Start 300 programs, `gsh` | 214.0 | 295.2 | 214.8 | level with dash |
| 300 pipes, `gsh` | 229.5 | 370.6 | 318.4 | 1.39x faster than dash |
| 3,000 $(echo), `gsh` | 3.0 | 1,552.0 | 847.5 | 280.64x faster than dash |
| Start two programs, `gsh` | 1.9 | 3.2 | 2.4 | 1.27x faster than dash |
| eval, 5,000 times, `gsh` | 5.7 | 32.1 | 9.8 | 1.71x faster than dash |
| source, 1,000 times, `gsh` | 7.6 | 13.8 | 10.6 | 1.39x faster than dash |
| read <(echo), 200 times, `gsh` | 38.3 | 79.1 | - | 2.07x faster than bash |
| for over 30,000 words, `gsh` | 4.9 | 47.0 | 13.1 | 2.65x faster than dash |
| for ((;;)), `gsh` | 2.1 | 37.4 | - | 17.50x faster than bash |
| Nested loops with break, `gsh` | 2.6 | 78.2 | 25.1 | 9.57x faster than dash |
| Build a 100 KB string, `gsh` | 2.0 | 3,115.4 | 676.9 | 340.14x faster than dash |
| s+=text, 50,000 times, `gsh` | 4.3 | 84.3 | - | 19.37x faster than bash |
| ${x#} ${x%}, `gsh` | 3.1 | 82.9 | 26.6 | 8.64x faster than dash |
| ${x//a/b} ${x:1:3}, `gsh` | 4.6 | 48.9 | - | 10.63x faster than bash |
| case with patterns, `gsh` | 4.0 | 69.8 | 25.8 | 6.39x faster than dash |
| [[ == ]] and =~, `gsh` | 4.5 | 66.1 | - | 14.62x faster than bash |
| Primes below 3,000, `gsh` | 3.7 | 48.3 | - | 13.11x faster than bash |
| Arrays, 20,000, `gsh` | 6.9 | 94.5 | - | 13.62x faster than bash |
| Tables, 5,000 keys, `gsh` | 2.6 | 22.8 | - | 8.68x faster than bash |
| Function calls, `gsh` | 4.8 | 108.6 | 30.4 | 6.39x faster than dash |
| fib 17, `gsh` | 3.4 | 48.5 | - | 14.21x faster than bash |
| echo 30,000 lines, `gsh` | 37.9 | 152.8 | 74.9 | 1.98x faster than dash |
| printf, four fields, `gsh` | 16.1 | 67.2 | 32.4 | 2.01x faster than dash |
| $(/bin/true) 100 times, `gsh` | 67.9 | 105.5 | 86.3 | 1.27x faster than dash |
| $(basename), `gsh` | 74.8 | 118.3 | 101.0 | 1.35x faster than dash |
| cat into while read, `gsh` | 5.9 | 247.5 | 187.2 | 31.95x faster than dash |
| A script with 3,300 functions, `gsh` | 5.8 | 26.4 | 9.3 | 1.61x faster than dash |
| A script with 20,000 commands, `gsh` | 5.5 | 26.1 | 9.4 | 1.72x faster than dash |
| Its own input from a pipe, `gsh` | 6.8 | 261.5 | 188.1 | 27.82x faster than dash |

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
