# All numbers

<!-- bench/chart.py writes this file. -->

24 December 2026, a Linux server with 12 cores, everything built with Blood 0.0.20. Wall time in ms, the median of 9 rounds in which the programs took turns. Every answer was compared.

- **Blood repo**: the tools in [Blood's own repository](https://github.com/anomalyco/blood), such as `bgrep` and `bsort`.
- **Maria**: [Maria's tools](https://github.com/maria-rcks).
- **Usual**: ripgrep, fd, jq, mawk, git and GNU's tools.

The last column compares with the fastest of the others. Within 3 in 100 counts as level.

**Fastest in 9 of 29 jobs, level in 1, behind in 19.**

Many of the gabtools jobs run on all cores and so use more processor time than a tool on one core. The result files in `bench/results` have both times and the range.

To repeat it: `bench/three.py --json FILE`, then `bench/chart.py FILE`.

## Grep

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Search a 45 MB file, `look` | 8.9 | 22.2 | 20.7 | 12.7 | 1.42x faster than Maria |
| Search a folder, many hits, `look` | 43.6 | 42.1 | 43.1 | 212.7 | 1.04x slower than ripgrep |
| Search a folder, few hits, `look` | 40.6 | 37.4 | 34.2 | 206.5 | 1.19x slower than Blood repo |
| Search a folder, pattern, `look` | 39.9 | 35.2 | 33.2 | 191.1 | 1.20x slower than Blood repo |
| Find by name, `files` | 17.5 | 18.3 | 9.8 | 12.7 | 1.79x slower than Blood repo |

## Tools

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Count equal lines, 300 kinds, `tally` | 12.6 | 231.8 | 98.2 | 127.5 | 7.78x faster than Blood repo |
| Count equal lines, all differ, `tally` | 209.3 | 749.8 | 909.6 | 399.0 | 1.91x faster than Maria |
| Diff, 200,000 lines, `dif` | 15.1 | 111.4 | 13.9 | 33.9 | 1.09x slower than Blood repo |
| Sort words, `core` | 85.1 | 328.8 | 55.7 | 205.0 | 1.53x slower than Blood repo |
| Sort a log, `core` | 108.8 | 316.7 | 91.0 | 256.0 | 1.20x slower than Blood repo |
| Count words, `core` | 11.5 | 62.8 | 9.8 | 11.9 | 1.17x slower than Blood repo |
| Count lines, `core` | 7.5 | 10.1 | 8.0 | 9.1 | 1.07x faster than Blood repo |
| uniq -c, `core` | 38.6 | 126.8 | - | 75.6 | 1.96x faster than Maria |
| Cut a field, `core` | 31.2 | 97.6 | - | 45.1 | 1.45x faster than Maria |
| cat, `core` | 72.9 | 69.2 | - | 61.4 | 1.19x slower than Maria |
| Last 1,000 lines, `core` | 1.1 | 1.1 | - | 0.6 | 1.90x slower than Maria |
| First 10 lines, `core` | 1.0 | 1.1 | - | 0.6 | 1.87x slower than Maria |
| sha256, `core` | 37.2 | 38.4 | 32.9 | 34.2 | 1.13x slower than Blood repo |
| Git summary, `gitlook` | 21.9 | 26.9 | - | 30.0 | 1.23x faster than git |
| Folder sizes, `weigh` | 41.9 | 113.6 | 30.1 | - | 1.39x slower than Blood repo |

## JSON

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Shape of 200,000 records, `jslook` | 242.2 | 15,867.0 | 2,471.9 | - | 10.21x faster than Blood repo |

## Floats

| Job | gabtools | Usual | Blood repo | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Statistics of a column, `nums` | 66.4 | 409.8 | 359.9 | - | 5.42x faster than Blood repo |
| Sort by number, `core` | 93.3 | 415.1 | 56.4 | 254.6 | 1.65x slower than Blood repo |

## Shell

| Job | gabtools | bash | dash | Maria | Against the best other |
|---|--:|--:|--:|--:|---|
| Start, `gsh` | 1.6 | 2.8 | 1.9 | 1.3 | 1.27x slower than Maria |
| Count to 300,000, `gsh` | 118.4 | 1,254.9 | 401.6 | 84.9 | 1.39x slower than Maria |
| Read 20,000 lines, `gsh` | 20.6 | 152.3 | 168.0 | 11.4 | 1.81x slower than Maria |
| Start 300 programs, `gsh` | 308.9 | 384.6 | 297.5 | 300.9 | 1.04x slower than dash |
| 300 pipes, `gsh` | 336.9 | 536.9 | 469.1 | 332.4 | level with Maria |
| 3,000 $(echo), `gsh` | 5.4 | 2,289.4 | 1,222.8 | 3.6 | 1.47x slower than Maria |

## Zlib and images

Rough: 23 December 2026 on an Apple M5 Pro that was very busy (load 45 to 100). Not in the count above.

| Job | gabtools | Usual |
|---|--:|--:|
| Pack a 20 MB log | 1,815 | 7,092 (gzip) |
| 4000x3000 PNG to a small JPEG | 1,624 | 1,981 (sips) |

## Size

The program file on an Apple M5 Pro, only the part for its processor. Shared libraries don't count, and most of the usual programs do more.

| Tool | Size | Beside | Its size |
|---|--:|---|--:|
| `look` | 1.6 MB | `rg` | 6.6 MB |
| `files` | 1.0 MB | `fd` | 3.0 MB |
| `jslook` | 598 KB | `jq` | 734 KB |
| `gsh` | 401 KB | `bash` | 668 KB |
| `nums` | 815 KB | `awk` | 154 KB |
| `dif` | 731 KB | `diff` | 122 KB |
| `weigh` | 848 KB | `du` | 70 KB |
| `shrink` | 797 KB | `gzip` | 89 KB |
| `fetch` | 1.8 MB | `curl` | 273 KB |
