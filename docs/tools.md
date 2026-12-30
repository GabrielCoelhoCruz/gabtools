# All tools

Each tool has `--help`. What they do differently from the usual ones is in [Known differences](differences.md). [Back to the README](../README.md).

| Tool | What it does | Instead of |
|---|---|---|
| `look` | Finds text and shows a few lines of each file, or prints line ranges | `grep -rn ... \| head`, `sed -n` |
| `files` | Finds files by name, largest or newest first | `find`, `fd` |
| `tally` | Counts equal lines | `sort \| uniq -c \| sort -rn` |
| `nums` | Sum, mean, median and percentiles of a column | an `awk` script |
| `jslook` | The shape of a JSON or JSONL file: paths, types, counts, an example | `jq` |
| `gabjq` | `jq` filters, on all cores | `jq` |
| `gabcsv` | Counts, picks, filters, sorts and converts CSV | a script |
| `gabsed` | A `sed` with GNU's everyday additions | `sed` |
| `gabawk` | A POSIX `awk` | `awk` |
| `gabtoml` | TOML to JSON, and edits that keep comments and order | a script |
| `gabsql` | Asks SQLite files with `SELECT`, and never writes to them | `sqlite3` |
| `gabmd` | Markdown for a terminal or as HTML | `glow`, `cmark` |
| `gabcat` | Prints files with syntax colours | `bat` |
| `loc` | Lines of code, comments and blanks by language | `cloc`, `tokei` |
| `pick` | A fuzzy filter from input to output, the best first | `fzf --filter` |
| `race` | Times commands in turns, and says when a difference is only noise | `hyperfine` |
| `dif` | What changed between two files or two folders, as a unified diff or in the other styles of `diff` | `diff`, `diff -ruN` |
| `gabpatch` | Applies a unified or Git diff to all of its files, or to none if a line doesn't fit | `patch`, `git apply` |
| `gitlook` | Branch, commits ahead of and behind `origin`, changes and last commits in one answer | `git status`, `git diff --stat`, `git log` |
| `ghlook` | A pull request in one answer: failed checks, reviews, open threads, comments | `gh pr view`, `gh pr checks` |
| `procs` | Programs by memory or processor time, by a pattern in the command line, and who listens on which port. `-k` sends signals, `--dry-run` shows to whom, and `--uptime` and `--mem` are about the whole machine | `ps`, `lsof`, `pgrep`, `pkill`, `kill`, `uptime`, `free` |
| `waitfor` | Waits for a line in a file, a file, a port, a command or the end of a program, and ends right then | `sleep 30; tail`, `until ...; do sleep 5; done` |
| `weigh` | The largest folders and files | `du` |
| `onbox` | Runs a command for this git checkout on another machine | `rsync` and `ssh` |
| `shrink` | Packs and unpacks gzip files, keeps the original | `gzip` |
| `img` | Size of an image, or a smaller copy | `sips` |
| `fetch` | Gets or sends over http and https, with curl's everyday options, and replaces a file only once all of the new one is there | `curl` |
| `core` | 63 everyday commands, such as `sort`, `ls`, `cp`, `du`, `xargs`, `stat`, `date` and `b3`: see `core --help` | the macOS ones |
| `gsh` | A shell for bash scripts that reads the whole script before it runs any of it | `sh` |
| `agentstat` | Counts tool calls, errors and skills in Claude Code history, and how long agents waited | a script |
| `web/webcount` | A WebAssembly module of 4 KB that counts lines, words and bytes | |

## Examples

```sh
look useState src               # 5 lines a file, 60 in all, and the full count
look src/app.ts:10-40 b.ts:7    # these lines
look -l useState src            # only the names of all files with a match
look -g '*.ts' -C2 useState src # only in these files, with two lines around
look -c TODO; look -o 'v[0-9.]+' # how many lines match in each file; only what matches
look 'use(\w+)' --replace 'get$1'  # shows it replaced, and changes no file
ghlook 42                       # or a link; -R owner/repo
procs :3000                     # who listens there, and how it was started; procs 4711 for one process
procs -p -f 'node .*vite'       # by a pattern in the command line, with parents; -q only tells by its status
dif -rq old new                 # which files differ; -N -x '*.o' -w -B -y as in diff
fetch -G --data-urlencode 'q=a b' -w '%{http_code}\n' https://example.com
git diff | gabpatch -R --dry-run   # what taking it back would change; -p N, -i FILE
waitfor 'passed|FAIL' test.log -p vitest  # or until vitest ends without saying either
onbox myserver -b dist -- make release
```

## Speed

Fastest in 77 of 100 jobs, level in 9, behind in 14. All 14 are behind Maria's tools: clearly in finding a program by its words, the uptime, a small file over https, and three shell jobs (`eval`, `source` and `$(/bin/true)` in loops), and by less than 10 in 100 or a tenth of a millisecond in the rest. [All numbers](numbers.md), or see them as [bars](https://gabrielcoelhocruz.github.io/gabtools/).

Linux on a virtual server with 12 processors of an AMD EPYC, 28 and 29 December 2026. "Blood repo" is the tools in Blood's own repository, such as `bgrep` and `bsort`. "Maria" is [Maria's tools](https://github.com/maria-rcks), which don't run on macOS. Many of the gabtools jobs run on all cores, so they use more processor time than a tool on one core. On a Mac the tools start more slowly, because macOS doesn't allow static programs.
