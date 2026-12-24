# All numbers

<!-- bench/chart.py writes this file. -->

24 December 2026, an Intel i5-13600K with 8 processors given to Linux (WSL 2), everything built with Blood 0.0.20, gabtools by `linux.sh`. Wall time in ms, the median of 11 rounds in which the programs took turns, with the output going to a file in memory. The answers were compared, with three limits: of the folder searches only that each found something, of the Markdown pages the number of headings, list items, tables and the like, and git summary, folder sizes, lines of code and Markdown for a terminal not at all, because each tool writes them in its own form.

- **Blood repo**: the tools in [Blood's own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.
- **Maria**: [Maria's tools](https://github.com/maria-rcks).
- **Usual**: ripgrep, fd, jq, mawk, fzf, git, pigz, vips, bat, sqlite3, cmark-gfm, Python's tomllib and GNU's tools.

The last column compares with the fastest of the others. Within 3 in 100 counts as level.

**Fastest in 38 of 52 jobs, level in 8, behind in 6.**

Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.

To repeat it: `bench/three.py --json FILE`, then `bench/chart.py FILE`.

## Grep

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Search a 36 MB file, `look` | 1.7 | 6.3 | 7.6 | 3.6 | 2.09x faster than Maria |
| Search a folder, many hits, `look` | 10.5 | 13.0 | 10.5 | 11.7 | level with Blood repo |
| Search a folder, few hits, `look` | 10.3 | 13.3 | 10.1 | 11.3 | level with Blood repo |
| Search a folder, pattern, `look` | 10.8 | 13.4 | 10.4 | 11.5 | 1.04x slower than Blood repo |
| Find by name, `files` | 2.2 | 5.6 | 1.8 | 2.4 | 1.19x slower than Blood repo |

## Tools

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Replace a word, `gabsed` | 11.6 | 71.4 | 14.3 | - | 1.24x faster than Blood repo |
| Replace with a pattern, `gabsed` | 17.4 | 437.0 | 54.4 | - | 3.13x faster than Blood repo |
| awk: a field where another fits, `gabawk` | 6.9 | 57.0 | 35.2 | - | 5.07x faster than Blood repo |
| awk: count by a field, `gabawk` | 12.5 | 74.9 | 65.6 | - | 5.27x faster than Blood repo |
| Count equal lines, 300 kinds, `tally` | 5.1 | 88.2 | 40.9 | 63.2 | 8.01x faster than Blood repo |
| Count equal lines, all differ, `tally` | 54.7 | 303.6 | 247.2 | 126.4 | 2.31x faster than Maria |
| Diff, 200,000 lines, `dif` | 3.1 | 25.7 | 3.5 | 9.1 | 1.10x faster than Blood repo |
| Sort words, `core` | 15.4 | 92.7 | 16.9 | 58.7 | 1.10x faster than Blood repo |
| Sort a log, `core` | 22.9 | 86.0 | 25.9 | 78.0 | 1.13x faster than Blood repo |
| Count words, `core` | 2.5 | 24.7 | 2.8 | 3.0 | 1.10x faster than Blood repo |
| Count lines, `core` | 2.1 | 2.7 | 2.5 | 2.2 | level with Maria |
| uniq -c, `core` | 9.6 | 52.1 | - | 21.8 | 2.26x faster than Maria |
| Cut a field, `core` | 8.5 | 36.0 | - | 11.5 | 1.36x faster than Maria |
| cat, `core` | 8.0 | 8.0 | - | 7.9 | level with Maria |
| Last 1,000 lines, `core` | 0.3 | 0.3 | - | 0.3 | level with Maria |
| First 10 lines, `core` | 0.2 | 0.3 | - | 0.1 | 1.13x slower than Maria |
| sha256, `core` | 13.7 | 16.4 | 14.0 | 15.3 | level with Blood repo |
| Git summary, `gitlook` | 4.3 | 5.8 | - | 6.3 | 1.34x faster than git |
| Folder sizes, `weigh` | 2.4 | 20.6 | 2.6 | - | 1.07x faster than Blood repo |
| Lines of code by language, `loc` | 17.9 | - | 12.9 | - | 1.38x slower than Blood repo |
| Fuzzy filter, 1,000,000 lines, `pick` | 12.4 | 95.5 | 10.4 | - | 1.19x slower than Blood repo |
| Color 400 KB of C, `gabcat` | 1.8 | 294.7 | 2.2 | - | 1.20x faster than Blood repo |
| Color 13 MB of C, `gabcat` | 11.7 | - | 43.1 | - | 3.70x faster than Blood repo |

## JSON

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| One field of each record, `gabjq` | 7.9 | 210.4 | 16.5 | - | 2.09x faster than Blood repo |
| Records where it holds, `gabjq` | 17.3 | 323.7 | 126.4 | - | 7.32x faster than Blood repo |
| Shape of 200,000 records, `jslook` | 84.3 | 7,326.5 | 937.3 | - | 11.12x faster than Blood repo |
| CSV: two columns, `gabcsv` | 11.7 | 40.2 | 18.9 | - | 1.62x faster than Blood repo |
| CSV: rows where it holds, `gabcsv` | 13.0 | 147.2 | 25.9 | - | 2.00x faster than Blood repo |

## SQLite

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| SQLite: group and sum, `gabsql` | 20.5 | 278.0 | 96.6 | - | 4.72x faster than Blood repo |
| SQLite: top 20, `gabsql` | 13.0 | 64.7 | 37.2 | - | 2.87x faster than Blood repo |
| SQLite: join, `gabsql` | 37.5 | 566.0 | 241.4 | - | 6.44x faster than Blood repo |
| SQLite: one row by its key, `gabsql` | 0.3 | 0.8 | 0.6 | - | 1.66x faster than Blood repo |

## Markdown and TOML

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Markdown to HTML, `gabmd` | 19.0 | 316.3 | 61.3 | - | 3.22x faster than Blood repo |
| Markdown for a terminal, `gabmd` | 26.9 | - | 88.0 | - | 3.27x faster than Blood repo |
| TOML to JSON, `gabtoml` | 18.8 | 1,556.3 | 39.3 | - | 2.09x faster than Blood repo |
| TOML: change one value, `gabtoml` | 15.2 | - | 32.9 | - | 2.16x faster than Blood repo |

## Zlib

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Pack a 36 MB log, `shrink` | 33.3 | 68.4 | - | - | 2.06x faster than pigz |
| Unpack it, `shrink` | 15.9 | 57.2 | - | - | 3.60x faster than pigz |

## Floats

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Statistics of a column, `nums` | 21.2 | 191.9 | 144.1 | - | 6.81x faster than Blood repo |
| Sort by number, `core` | 19.4 | 115.0 | 19.0 | 72.1 | level with Blood repo |

## Images

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| 4000x3000 PNG to a small JPEG, `img` | 84.1 | 179.9 | - | - | 2.14x faster than vips |

## Shell

| Job | gabtools | bash | dash | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Start, `gsh` | 0.2 | 1.1 | 0.3 | 0.8 | 1.79x faster than dash |
| Count to 300,000, `gsh` | 7.3 | 431.5 | 171.6 | 57.8 | 7.96x faster than Maria |
| Read 20,000 lines, `gsh` | 2.5 | 40.0 | 28.8 | 7.8 | 3.11x faster than Maria |
| Start 300 programs, `gsh` | 53.1 | 73.1 | 53.2 | 52.3 | level with Maria |
| 300 pipes, `gsh` | 60.6 | 119.2 | 96.8 | 58.5 | 1.03x slower than Maria |
| 3,000 $(echo), `gsh` | 1.1 | 506.6 | 294.6 | 2.3 | 2.06x faster than Maria |

## Size

The program file on an Apple M5 Pro, only the part for its processor. Shared libraries don't count, and most of the usual programs do more.

| Tool | Size | Beside | Its size |
|---|--:|---|--:|
| `look` | 1.7 MB | `rg` | 6.6 MB |
| `files` | 1.1 MB | `fd` | 3.0 MB |
| `gsh` | 683 KB | `bash` | 668 KB |
| `dif` | 731 KB | `diff` | 122 KB |
| `weigh` | 1.0 MB | `du` | 70 KB |
| `shrink` | 980 KB | `gzip` | 89 KB |
| `fetch` | 1.8 MB | `curl` | 273 KB |
| `gabjq` | 2.0 MB | `jq` | 734 KB |
| `gabsed` | 1.3 MB | `sed` | 88 KB |
| `gabawk` | 1.6 MB | `awk` | 154 KB |
| `pick` | 831 KB | `fzf` | 5.5 MB |
| `gabcat` | 1.0 MB | `bat` | 6.4 MB |
| `gabsql` | 1.3 MB | `sqlite3` | 1.6 MB |
