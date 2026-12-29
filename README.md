# gabtools

Small command line tools for working with coding agents, written in [Blood](https://blood-lang.org).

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

Each tool has `--help`.

## Install

`./install.sh` builds the tools and links them into `~/.local/bin`. For Linux on x86-64, `./linux.sh FOLDER` builds small static files that start faster; it needs Blood 0.0.26, clang, lld and musl. `fetch` also needs cmake, ninja, the headers of a C++ library and, the first time, the network: `linux/fetch/libs.sh` builds libcurl, AWS-LC and zlib from pinned sources. A security fix in one of them needs a new build; that file says how, and `fetch --version` shows what is inside. `./install.sh` on Linux uses the system's libcurl instead and needs `libcurl4-openssl-dev` or the like. `web/build.sh` builds the WebAssembly module and needs `brew install lld`.

## Numbers

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" width="760" alt="Bars for ten jobs. gabtools is fastest at searching a 36 MB file, 5.2 ms beside 17.8 ms for ripgrep, at searching 40 small files, replacing with a pattern, counting by a field, joining two SQLite tables, turning Markdown into HTML, sorting words and counting to 300,000 in a shell. Maria's tools are a little faster at finding files by name and at taking one field of each JSON record.">
</picture>

Fastest in 77 of 100 jobs, level in 9, behind in 14. All 14 are behind Maria's tools: clearly in finding a program by its words, the uptime, a small file over https, and three shell jobs (`eval`, `source` and `$(/bin/true)` in loops), and by less than 10 in 100 or a tenth of a millisecond in the rest. [All numbers](docs/numbers.md), or see them as [bars](https://gabrielcoelhocruz.github.io/gabtools/).

Linux on a virtual server with 12 processors of an AMD EPYC, 28 and 29 December 2026. "Blood repo" is the tools in Blood's own repository, such as `bgrep` and `bsort`. "Maria" is [Maria's tools](https://github.com/maria-rcks), which don't run on macOS. Many of the gabtools jobs run on all cores, so they use more processor time than a tool on one core. On a Mac the tools start more slowly, because macOS doesn't allow static programs.

## Known differences

- `look` counts matching lines, leaves out binary files, and follows `.gitignore`. `-a` searches everything but binary files.
- `tally` compares whole lines. `uniq` stops at a zero byte.
- `core` refuses options it doesn't know. `bench/core_check.py` makes random calls beside the macOS tools. `cut` and `uniq` end a last line that the file leaves open, as GNU's do.
- `gsh` runs scripts for bash 5.2. It refuses what it doesn't know before it runs anything: expanding aliases, `compgen` with `-F`, `-C`, `-G` or `-o`, `complete`, `bind`, `enable`, `history`, `/dev/tcp`, `set -k`, `-t` and `-v`, `set +B` inside of anything, `shopt -s varredir_close`, `${x~}`, and a file number that no `ulimit -n` allows. It also refuses two commands with a `;` between them behind a here-document in `$( )`, because bash 5.2 loses that `;` and runs them as one. Text that only exists while the script runs, for `eval` or in a file for `source`, is checked at that moment: if something in it isn't known, none of it runs and the script ends with status 2. A mistake in such a text also means that none of it runs, where bash runs the lines before it. `bench/gsh_check.py` compares it with bash, also with random everyday scripts. Where it isn't like bash, with the number of the 2,884 case files of Maria's shell that show it:
  - Complaints have their own words, and don't name the script and the line (11).
  - A script from standard input is read to its end first, so its commands can't read lines of it (5).
  - bash keeps files of its own from number 10 on while a command has redirections, and a script can write to them or close them by accident. In `gsh` they aren't there, so 10 is what the script made it (48).
  - Traps run at the same moments, but with nested `eval`, pipelines, `lastpipe` or `set -E` the one for ERR can run once more or less, and `$BASH_COMMAND`, `$PIPESTATUS`, `$FUNCNAME` and local variables in a trap can be those of the command around it, above all after an error or a signal inside of a function (70).
  - `x=1 f` and `x=1 eval ...` where the function or the text itself exports, unsets, declares or makes read-only that same `x`: what is left of `x` behind it can differ, and so can an `x` that is a list or was declared with `-i`, `-l` or `-u`, which gets the plain text. References (`declare -n`) that lead to themselves or have no name yet (61).
  - `set -o posix` changes the main things only: not the format of `trap`, `export -p` and `kill -l`, not lists in front of a command, and not every error that ends a POSIX shell (45).
  - Jobs and signals: what a trap for CHLD counts, Ctrl+C that reaches only the shell or a part of it, lists of jobs under `set -m`, `trap -p` inside of a job, which doesn't show that Ctrl+C is ignored, and `wait -n`, `wait %+` and `wait` for the same job twice (33).
  - `declare -p`, `set` and `hash` leave out `BASH_ALIASES`, `BASH_ARGC`, `BASH_ARGV`, `BASH_CMDS`, `BASH_LOADABLES_PATH`, `COMP_WORDBREAKS`, `HISTCMD` and, unless the script asks for it, `$_`. Names, values and `[ ]` that bash calls wrong can have another status, and a declaration that fails can leave another value (33). `compgen` gives files and commands sorted.
  - File patterns: `GLOBIGNORE` with a `/` or for names that start with a dot, such names behind `@( )` and its like, characters by name as in `[[.period.]]`, and texts with bytes that are no UTF-8, which `gsh` takes for one character each. A file whose name is no UTF-8 can't be given to a program (32).
  - An empty `IFS`, or one with letters in it, together with `${x-$@}`, `${*:-y}` or `${!list[@]}` (13).
  - A mistake that bash only meets when it gets to that line, such as a quote or a `[` that never closes, is found before anything runs or at another moment (11).
  - A wrong sum such as `n++ + )` is found before any of it is worked out, so `n` stays as it was. `let` with several sums, and `<( )` or `>( )` without commands or glued to a word (10).
  - `$LINENO` behind a `$( )` of several lines (5).
  - `=~` uses the C library's patterns, and those of `gabsed` for what C libraries see differently, such as `\b`, `\1` and `{,2}`. What POSIX leaves open, such as `\d` or `[[=ab=]]`, can be an error or not (4).
  - And what no script should depend on, one by one: a `$( )` in the `[ ]` of a part of a sum that is passed over, as in `$((0 && a[$(cmd)]))`, which doesn't run, `cat &` in a `{ }` with its own input, numbers beyond 32 bits, `break` out of a `$( )`, `pushd` with too many folders, dates of more than 128 letters and the like (27).
  - A builtin in the last part of a pipeline, or in a `( )`, that writes to a pipe nobody reads any more ends all of the shell with SIGPIPE, where bash only ends that part.
  - A signal that ends the shell while it waits to open a named pipe only counts once the pipe is open.
  - Files that `exec` opens with a number from 3 on lie at 100 and up as long as only the shell has them, which `ls /proc/$$/fd` shows. Programs find them under their own number. With `ulimit -n 256`, as on macOS, about 120 of them fit, and in bash 245.
  - It reads the script's own input from a pipe byte by byte, as bash does, because reading ahead could give two readers of one pipe the same lines. Only a `while read` loop that ends with the input and does nothing but change variables takes large pieces. Other loops are slower there than in Maria's shell.
  - It has no line editing, history or completion. Don't use it as `/bin/sh`.
- `gabsed`, `gabawk` and `gabjq` refuse what they don't know in the same way. In a group with `|`, `gabsed` takes the longest choice, as POSIX and macOS do, and GNU's the first. `gabawk` counts bytes, not letters.
- `dif` takes the options of GNU diff 3.10 for its styles, for what doesn't count and for folders, and answers as it does, but writes a unified diff without being asked. `--normal` is what `diff` does then. Its `-s` counts lines, so GNU's `-s` is `--report-identical-files` here. Its headers have no times, except the one of 1970 by which `patch` knows a file that `-N` makes up. Letters beyond ASCII stay as they are in names. Where several diffs are equally short it can pick another one. `-E` also counts beside `-Z`, where GNU's forgets it. A file that isn't text needs `-a`. It refuses what it doesn't know, such as `-D`, `-l`, `-t`, `-T` and two styles at once. `--horizon-lines` changes nothing. Names in a folder go by their bytes.
- `strftime` in `gabawk` writes the same on every system and refuses years that C can't hold, where mawk crashes. Without a format it is `%c`, as mawk's. `%s` for a time in UTC is that time, where mawk gives the moment at which the local clock shows it. Its flag for UTC is what counts as true in `awk`, as gawk's. `core shasum` has no 224, 512224, 512256, `-U` and `-0`, and a list with one of those fails.
- `gabjq` has jq 1.7.1's functions for dates. `date`, `dateadd` and `datesub` are in neither. `strflocaltime` gives the zone's name and offset of that day, as jq 1.8.1 does, where 1.7.1 always gives those of winter. `mktime` also gives back the last two seconds before 1970, which jq calls an error. `strptime` reads the offset for `%z` but doesn't apply it, as jq does on Linux and not on macOS. Day 366 of a short year is the first of the next. In `{a: ...}` it takes operators, `if`, `reduce` and `{b}?` without brackets, as jq 1.8.1 does; for 1.7.1 those are syntax errors.
- `gabsql` reads one `SELECT`. It refuses window functions, JSON functions, UTF-16 databases and a few more. A sum of decimals over a join can differ from SQLite's in the last digits.
- `gabtoml` writes dates, `inf` and `nan` as text in JSON. `fmt` ends lines with `\n`.
- `gabmd` leaves out raw HTML and links such as `javascript:` unless `--unsafe-html` is given. It has no footnotes.
- `gabcat` gives a code block inside Markdown one colour.
- `core rm` never removes `/`, `.`, `..`, the home folder or one above it.
- `fetch` leaves encryption and certificates to libcurl: the system's on macOS (LibreSSL), and on Linux one built in with AWS-LC. It takes TLS 1.2 or newer, checks certificates against the system's list, or on Linux against `SSL_CERT_FILE` and `SSL_CERT_DIR` alone if they are set, and refuses a certificate it can't check unless `-k` is given. The Linux build speaks HTTP/1.1, unpacks gzip and deflate, and doesn't convert names such as `é.com`. Unlike curl it ends with 1 for a status from 400 on, after printing the body, or with 22 and no body for `-f`. With `-o` such a reply, or half of one, leaves the file as it was; on success it replaces the file with a new inode, so a hard link keeps the old text. It follows up to 10 redirects without `-L` too, but not with `-H`, `-d` or `-X`; an `https://` address is never redirected to `http://` (and with `-L`, libcurl drops `Authorization` and `Cookie` on another host, while other custom headers still go along). `-w` ends with status 1 for a status from 400 on, too, and takes the 22 values that `tools/fetch/report.blood` lists. Data for `-G` that has a blank in it needs `--data-urlencode`. It reads no `.curlrc` and refuses options it doesn't know.
- `onbox` keeps files with names like `.env` or `*.pem` here. It goes by the name only. A file deleted here stays on the other machine.
- `gabpatch` takes no line that is different or in another place, where others shift a hunk or skip lines. It refuses renames, links, submodules, binary files, merges, and names outside the folder or in `.git`. Without `-p` it cuts one folder from the names of a Git diff and none from others. Git's file modes count too. It gives a file a new inode, so a hard link to it keeps the old text.
- `ghlook` asks again for each 100 checks, reviews or conversations more, and gives up with an error if GitHub leaves something out, because half of a list could hide the check that failed.
- `look --replace` has no short `-r`, since `grep -rn` out of habit would then replace with `n`.
- `core sha256sum -c` and its like read lists as GNU's do, but a line without a file name is never one of a list, and `b2sum` knows sums of 512 bits only.
- On macOS, `procs` can't see the processes of other users.
- `waitfor` finds a line that was there before it started, as `grep` does. `waitfor FILE` waits until the file has text in it, and says so if it stays empty. It notices a file that was written again, except one that also grew, kept its first and last 64 KB and changed only between them. `-p NAME` compares plain text, not a pattern, and leaves out command lines with `waitfor` in them. It gives up after 540 seconds with status 124, because many agents end a command after 600.
- `shrink` writes files over 1 MB as several gzip members, which every gunzip joins.

## Work on it

`blood test && blood check && blood lint`, then `bench/core_check.py` (again with `BIG=80000` for the parallel code), the other `bench/*_check.py` (`tree_check.py` needs a folder, and `agentstat_check.py` only prints the reference that `bench/bench.py` compares with). `lib/lines` reads, splits and sorts large texts on all cores. `lib/tree` walks folders, with every worker working as it goes. `lib/clock` writes and reads dates. `lib/posix` has the regular expressions of `sed` and `awk`. `bench/dif_check.py` needs GNU diff; for a machine without it, `RECORD=FILE` on one that has it writes down the answers and `ANSWERS=FILE` compares with them. `linux/memory.c` is the memory for the static build, and `linux/steps.c` finds the functions that a start needs, which `linux.sh` puts next to each other. `bench/three.py --json FILE` runs the race on Linux, and `bench/chart.py FILE` draws the charts and pages in `docs` from it.

## Licence

[MIT](LICENSE). The Linux build of `fetch` contains other projects' code: see [THIRD-PARTY.md](THIRD-PARTY.md).
