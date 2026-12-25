# All numbers

<!-- bench/chart.py writes this file. -->

24 December 2026, an Intel i5-13600K with 8 processors given to Linux (WSL 2), everything built with Blood 0.0.22 (Maria's shell with 0.0.20, as its README says), gabtools by `linux.sh`. Wall time in ms, the median of 11 rounds in which the programs took turns, with the output going to a file in memory. The answers were compared, with three limits: of the folder searches only that each found something, of the Markdown pages the number of headings, list items, tables and the like, and git summary, folder sizes, lines of code and Markdown for a terminal not at all, because each tool writes them in its own form.

- **Blood repo**: the tools in [Blood's own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.
- **Maria**: [Maria's tools](https://github.com/maria-rcks), in their versions of the same day. What they don't know themselves they pass on to the usual tool. In the git summary that was `status`; `diff` and `log` were their own.
- **Usual**: ripgrep, fd, jq, mawk, fzf, git, pigz, vips, bat, sqlite3, cmark-gfm, Python's tomllib and GNU's tools.

The last column compares with the fastest of the others. Within 3 in 100 counts as level.

**Fastest in 62 of 78 jobs, level in 12, behind in 4.**

Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.

To repeat it: `bench/three.py --runs 11 --json FILE`, then `bench/chart.py FILE`.

## Grep

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Search a 36 MB file, `look` | 1.7 | 6.3 | 6.2 | 3.6 | 2.12x faster than Maria |
| Search a folder, many hits, `look` | 10.3 | 13.4 | 10.4 | 11.4 | level with Blood repo |
| Search a folder, few hits, `look` | 10.2 | 13.0 | 10.2 | 11.7 | level with Blood repo |
| Search a folder, pattern, `look` | 10.3 | 13.7 | 10.3 | 11.3 | level with Blood repo |
| Search one small file, `look` | 0.28 | 1.2 | 0.68 | 0.24 | 1.17x slower than Maria |
| Search 40 small files, `look` | 0.34 | 2.7 | 1.4 | 0.32 | 1.06x slower than Maria |
| Search a log for either of two words, `look` | 1.9 | 7.8 | 5.4 | 4.0 | 2.08x faster than Maria |
| Find by name, `files` | 1.6 | 5.3 | 2.0 | 2.3 | 1.29x faster than Blood repo |

## Tools

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Replace a word, `gabsed` | 11.8 | 71.8 | 15.1 | - | 1.28x faster than Blood repo |
| Replace with a pattern, `gabsed` | 18.2 | 435.2 | 57.6 | - | 3.17x faster than Blood repo |
| awk: a field where another fits, `gabawk` | 7.0 | 57.1 | 35.5 | - | 5.09x faster than Blood repo |
| awk: count by a field, `gabawk` | 12.6 | 74.9 | 67.2 | - | 5.32x faster than Blood repo |
| Count equal lines, 300 kinds, `tally` | 5.5 | 89.6 | 42.3 | 64.2 | 7.64x faster than Blood repo |
| Count equal lines, all differ, `tally` | 61.5 | 305.9 | 261.0 | 132.8 | 2.16x faster than Maria |
| Diff, 200,000 lines, `dif` | 3.2 | 27.1 | 3.6 | 8.4 | 1.11x faster than Blood repo |
| Sort words, `core` | 17.3 | 92.8 | 17.2 | 55.9 | level with Blood repo |
| Sort a log, `core` | 22.2 | 93.5 | 25.6 | 77.7 | 1.15x faster than Blood repo |
| Count words, `core` | 2.3 | 24.7 | 2.8 | 3.0 | 1.19x faster than Blood repo |
| Count lines, `core` | 2.0 | 2.7 | 2.4 | 2.2 | 1.07x faster than Maria |
| uniq -c, `core` | 9.8 | 52.2 | - | 21.9 | 2.24x faster than Maria |
| Cut a field, `core` | 8.3 | 36.1 | - | 11.9 | 1.44x faster than Maria |
| cat, `core` | 8.3 | 8.4 | - | 8.2 | level with Maria |
| Last 1,000 lines, `core` | 0.18 | 0.33 | - | 0.20 | 1.11x faster than Maria |
| First 10 lines, `core` | 0.17 | 0.32 | - | 0.15 | 1.13x slower than Maria |
| sha256, `core` | 13.8 | 16.4 | 14.0 | 15.3 | level with Blood repo |
| Git summary, `gitlook` | 4.3 | 6.1 | - | 6.5 | 1.41x faster than git |
| Folder sizes, `weigh` | 2.2 | 20.9 | 2.5 | - | 1.12x faster than Blood repo |
| Lines of code by language, `loc` | 12.8 | - | 13.2 | - | level with Blood repo |
| Fuzzy filter, 1,000,000 lines, `pick` | 6.0 | 96.8 | 10.7 | - | 1.79x faster than Blood repo |
| Color 400 KB of C, `gabcat` | 1.4 | 295.0 | 2.0 | - | 1.42x faster than Blood repo |
| Color 13 MB of C, `gabcat` | 20.1 | - | 47.8 | - | 2.38x faster than Blood repo |

## JSON

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| One field of each record, `gabjq` | 7.3 | 208.4 | 16.7 | - | 2.30x faster than Blood repo |
| Records where it holds, `gabjq` | 17.7 | 325.0 | 123.2 | - | 6.95x faster than Blood repo |
| Shape of 200,000 records, `jslook` | 84.4 | 7,356.5 | 936.9 | - | 11.11x faster than Blood repo |
| CSV: two columns, `gabcsv` | 11.4 | 40.0 | 19.2 | - | 1.69x faster than Blood repo |
| CSV: rows where it holds, `gabcsv` | 12.2 | 146.6 | 26.4 | - | 2.16x faster than Blood repo |

## SQLite

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| SQLite: group and sum, `gabsql` | 22.2 | 287.2 | 101.0 | - | 4.55x faster than Blood repo |
| SQLite: top 20, `gabsql` | 12.7 | 65.5 | 38.2 | - | 3.02x faster than Blood repo |
| SQLite: join, `gabsql` | 43.3 | 588.6 | 350.7 | - | 8.10x faster than Blood repo |
| SQLite: one row by its key, `gabsql` | 0.26 | 0.71 | 0.57 | - | 2.19x faster than Blood repo |

## Markdown and TOML

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Markdown to HTML, `gabmd` | 21.0 | 318.8 | 60.9 | - | 2.90x faster than Blood repo |
| Markdown for a terminal, `gabmd` | 28.8 | - | 88.8 | - | 3.08x faster than Blood repo |
| TOML to JSON, `gabtoml` | 18.1 | 1,564.6 | 40.1 | - | 2.21x faster than Blood repo |
| TOML: change one value, `gabtoml` | 17.6 | - | 34.8 | - | 1.98x faster than Blood repo |

## Zlib

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Pack a 36 MB log, `shrink` | 36.5 | 80.6 | - | - | 2.21x faster than pigz |
| Unpack it, `shrink` | 17.1 | 57.0 | - | - | 3.34x faster than pigz |

## Floats

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Statistics of a column, `nums` | 21.9 | 193.4 | 147.1 | - | 6.71x faster than Blood repo |
| Sort by number, `core` | 19.6 | 125.7 | 19.0 | 71.5 | level with Blood repo |

## Images

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| 4000x3000 PNG to a small JPEG, `img` | 85.9 | 178.2 | - | - | 2.07x faster than vips |

## Shell

| Job | gabtools | bash | dash | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Start, `gsh` | 0.14 | 0.89 | 0.30 | 0.61 | 2.14x faster than dash |
| Count to 300,000, `gsh` | 7.3 | 428.7 | 171.1 | 58.1 | 7.97x faster than Maria |
| Read 20,000 lines, `gsh` | 2.4 | 40.4 | 28.8 | 8.1 | 3.35x faster than Maria |
| Start 300 programs, `gsh` | 54.0 | 75.3 | 54.1 | 53.9 | level with Maria |
| 300 pipes, `gsh` | 62.6 | 126.6 | 97.7 | 61.7 | level with Maria |
| 3,000 $(echo), `gsh` | 1.1 | 503.8 | 295.9 | 2.2 | 1.96x faster than Maria |
| Start two programs, `gsh` | 0.55 | 1.4 | 0.70 | 1.0 | 1.27x faster than dash |
| for over 30,000 words, `gsh` | 2.2 | 27.0 | 6.9 | 3.6 | 1.68x faster than Maria |
| for ((;;)), `gsh` | 1.6 | 25.6 | - | 3.7 | 2.28x faster than Maria |
| Nested loops with break, `gsh` | 1.6 | 50.4 | 17.2 | 6.8 | 4.13x faster than Maria |
| Build a 100 KB string, `gsh` | 0.83 | 1,164.3 | 252.0 | 4.6 | 5.52x faster than Maria |
| s+=text, 50,000 times, `gsh` | 1.9 | 51.7 | - | 5.8 | 3.12x faster than Maria |
| ${x#} ${x%}, `gsh` | 1.5 | 50.6 | 15.7 | 8.8 | 6.01x faster than Maria |
| ${x//a/b} ${x:1:3}, `gsh` | 2.6 | 30.2 | - | 9.0 | 3.44x faster than Maria |
| case with patterns, `gsh` | 4.3 | 42.4 | 15.6 | 14.6 | 3.41x faster than Maria |
| [[ == ]] and =~, `gsh` | 2.6 | 40.7 | - | 5.8 | 2.23x faster than Maria |
| Primes below 3,000, `gsh` | 1.6 | 33.1 | - | 3.7 | 2.30x faster than Maria |
| Arrays, 20,000, `gsh` | 4.6 | 48.7 | - | 7.6 | 1.66x faster than Maria |
| Tables, 5,000 keys, `gsh` | 1.7 | 13.0 | - | 2.7 | 1.63x faster than Maria |
| Function calls, `gsh` | 2.3 | 64.5 | 19.0 | 9.7 | 4.23x faster than Maria |
| fib 17, `gsh` | 1.9 | 29.8 | - | 4.1 | 2.23x faster than Maria |
| echo 30,000 lines, `gsh` | 10.4 | 70.4 | 28.4 | 16.4 | 1.59x faster than Maria |
| printf, four fields, `gsh` | 4.6 | 31.0 | 12.7 | 10.7 | 2.32x faster than Maria |
| $(/bin/true) 100 times, `gsh` | 19.3 | 29.9 | 23.1 | 18.7 | level with Maria |
| $(basename), `gsh` | 20.2 | 33.5 | 26.6 | 20.6 | level with Maria |
| cat into while read, `gsh` | 3.3 | 56.2 | 27.3 | 9.6 | 2.91x faster than Maria |
| A script with 3,300 functions, `gsh` | 3.6 | 12.4 | 4.5 | 5.5 | 1.26x faster than dash |
| A script with 20,000 commands, `gsh` | 4.5 | 14.3 | 5.1 | 5.8 | 1.12x faster than dash |
| Its own input from a pipe, `gsh` | 22.9 | 54.0 | 27.1 | 7.4 | 3.08x slower than Maria |

## Size

The program file on an Apple M5 Pro, only the part for its processor. Shared libraries don't count, and most of the usual programs do more.

| Tool | Size | Beside | Its size |
|---|--:|---|--:|
| `look` | 1.7 MB | `rg` | 6.6 MB |
| `files` | 1.1 MB | `fd` | 3.0 MB |
| `gsh` | 749 KB | `bash` | 668 KB |
| `dif` | 764 KB | `diff` | 122 KB |
| `weigh` | 1.1 MB | `du` | 70 KB |
| `shrink` | 1.0 MB | `gzip` | 89 KB |
| `fetch` | 1.8 MB | `curl` | 273 KB |
| `gabjq` | 2.0 MB | `jq` | 734 KB |
| `gabsed` | 1.3 MB | `sed` | 88 KB |
| `gabawk` | 1.6 MB | `awk` | 154 KB |
| `pick` | 881 KB | `fzf` | 5.5 MB |
| `gabcat` | 1.1 MB | `bat` | 6.4 MB |
| `gabsql` | 1.4 MB | `sqlite3` | 1.6 MB |
