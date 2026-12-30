# Known differences

Where the tools differ from the usual ones, and what they refuse. [Back to the README](../README.md).

## look

- `look` counts matching lines, leaves out binary files, and follows `.gitignore`. `-a` searches everything but binary files.
- `look --replace` has no short `-r`, since `grep -rn` out of habit would then replace with `n`.

## spot

- `spot` and `pylook` read hidden files and folders such as `.github`, unlike `rg`, but not `.git`, `.venv` and what git ignores.
- `spot` looks for names, not for patterns. It tells a definition from the line alone, by words such as `def`, `fn` and `class` or by its looks, in any language, so it can take one for a use or the other way round. `look` and `gabgrep` are for patterns and phrases.
- It shows a few lines of each kind and always says how many there are. A name of only small letters is also a word of sentences: lines where it may be just that are counted, not shown.
- For a name that isn't there it offers close ones: another case, a slip or two, or longer names with it in them. It says so in the first line. The status is 1 if nothing stands in for it.
- It reads the folder anew every time. On a Mac nearly all of its time is the system opening files, so a folder with 2,500 files takes about 35 ms.

## pylook

- `pylook` follows names, imports, `self`, annotations, `with`, `super()`, what functions give back and the types of Python's own library. It doesn't know what a loop takes out of a list or what packages give back. Then `check` says nothing, and `uses` names the class if no other has all that is asked of the value there, or puts the place under `perhaps`, by line number and what stands before the dot. `uses` also goes by what callers pass, `check` doesn't. `check` leaves a file's undefined names alone if the file makes names while it runs, as with `globals()[name] = ...`, and doesn't look into a module that is found only through `sys.path`. A type checker such as basedpyright finds more mistakes with members and arguments, in seconds.
- It reports only what can't be otherwise, so no problems doesn't mean that all is right. Lines with `# noqa` or `# type: ignore` are left out.
- A missing package is only reported if there is a `.venv` or `venv`, or if the package is part of the project.
- What it knows of Python's library is that of 3.13 and typeshed, of all systems together.
- It isn't a language server.

## gabgrep

- `gabgrep` answers as GNU's and macOS's `grep` do, and `bench/grep_check.py` compares it with either. Where those two differ, as for `-I -c` or `-o` with an empty pattern among others, it does as GNU's. It refuses what it doesn't know, such as `-P`, `-b`, `-o` together with `-w`, and `\1` together with `-w`, `-x` or several patterns.
- `\d` and `\D` are digits, as on macOS. GNU's takes `\d` for a `d`.
- `-r` shows the files in the order of their names, and never follows links in a folder, also as `-R`.
- Letters beyond ASCII count as letters at `\<`, `\>` and `\b` in every locale.
- With `-m` and `-A`, the lines behind the last one are shown even if one of them fits, as on macOS.

## tally

- `tally` compares whole lines. `uniq` stops at a zero byte.

## gabsed, gabawk and gabjq

- `gabsed`, `gabawk` and `gabjq` refuse what they don't know in the same way as `gsh`. In a group with `|`, `gabsed` takes the longest choice, as POSIX and macOS do, and GNU's the first. `gabawk` counts bytes, not letters.
- `strftime` in `gabawk` writes the same on every system and refuses years that C can't hold, where mawk crashes. Without a format it is `%c`, as mawk's. `%s` for a time in UTC is that time, where mawk gives the moment at which the local clock shows it. Its flag for UTC is what counts as true in `awk`, as gawk's.
- `gabjq` has jq 1.7.1's functions for dates. `date`, `dateadd` and `datesub` are in neither. `strflocaltime` gives the zone's name and offset of that day, as jq 1.8.1 does, where 1.7.1 always gives those of winter. `mktime` also gives back the last two seconds before 1970, which jq calls an error. `strptime` reads the offset for `%z` but doesn't apply it, as jq does on Linux and not on macOS. Day 366 of a short year is the first of the next. In `{a: ...}` it takes operators, `if`, `reduce` and `{b}?` without brackets, as jq 1.8.1 does; for 1.7.1 those are syntax errors.

## gabsql

- `gabsql` reads one `SELECT`. It refuses window functions, JSON functions, UTF-16 databases and a few more. A sum of decimals over a join can differ from SQLite's in the last digits.

## gabtoml

- `gabtoml` writes dates, `inf` and `nan` as text in JSON. `fmt` ends lines with `\n`.

## gabmd

- `gabmd` leaves out raw HTML and links such as `javascript:` unless `--unsafe-html` is given. It has no footnotes.

## gabcat

- `gabcat` gives a code block inside Markdown one colour.

## dif

- `dif` takes the options of GNU diff 3.10 for its styles, for what doesn't count and for folders, and answers as it does, but writes a unified diff without being asked. `--normal` is what `diff` does then. Its `-s` counts lines, so GNU's `-s` is `--report-identical-files` here. Its headers have no times, except the one of 1970 by which `patch` knows a file that `-N` makes up. Letters beyond ASCII stay as they are in names. Where several diffs are equally short it can pick another one. `-E` also counts beside `-Z`, where GNU's forgets it. A file that isn't text needs `-a`. It refuses what it doesn't know, such as `-D`, `-l`, `-t`, `-T` and two styles at once. `--horizon-lines` changes nothing. Names in a folder go by their bytes.

## gabpatch

- `gabpatch` takes no line that is different or in another place, where others shift a hunk or skip lines. It refuses renames, links, submodules, binary files, merges, and names outside the folder or in `.git`. Without `-p` it cuts one folder from the names of a Git diff and none from others. Git's file modes count too. It gives a file a new inode, so a hard link to it keeps the old text.

## ghlook

- `ghlook` asks again for each 100 checks, reviews or conversations more, and gives up with an error if GitHub leaves something out, because half of a list could hide the check that failed.

## procs

- `procs -t` prints numbers as `lsof -t` and `pgrep` do.
- On macOS, `procs` can't see the processes of other users.

## waitfor

- `waitfor` finds a line that was there before it started, as `grep` does. `waitfor FILE` waits until the file has text in it, and says so if it stays empty. It notices a file that was written again, except one that also grew, kept its first and last 64 KB and changed only between them. `-p NAME` compares plain text, not a pattern, and leaves out command lines with `waitfor` in them. It gives up after 540 seconds with status 124, because many agents end a command after 600.

## onbox

- `onbox` keeps files with names like `.env` or `*.pem` here. It goes by the name only. A file deleted here stays on the other machine.

## shrink

- `shrink` writes files over 1 MB as several gzip members, which every gunzip joins.

## fetch

- `fetch` leaves encryption and certificates to libcurl: the system's on macOS (LibreSSL), and on Linux one built in with AWS-LC. It takes TLS 1.2 or newer, checks certificates against the system's list, or on Linux against `SSL_CERT_FILE` and `SSL_CERT_DIR` alone if they are set, and refuses a certificate it can't check unless `-k` is given. The Linux build speaks HTTP/1.1, unpacks gzip and deflate, and doesn't convert names such as `é.com`. Unlike curl it ends with 1 for a status from 400 on, after printing the body, or with 22 and no body for `-f`. With `-o` such a reply, or half of one, leaves the file as it was; on success it replaces the file with a new inode, so a hard link keeps the old text. `-O` and `-D` replace a file in the same way, and the headers of an error reply are written too. It follows up to 10 redirects without `-L` too, but not with `-H`, `-d`, `-X`, `-b`, `-c` or `-e`; an `https://` address is never redirected to `http://` (and with `-L`, libcurl drops `Authorization` and `Cookie` on another host, while other custom headers still go along). `-w` ends with status 1 for a status from 400 on, too, and takes the 22 values that `tools/fetch/report.blood` lists. Cookies given as text with `-b` aren't sent to another server, except on macOS together with a cookie file, `-c` or a `Cookie:` header. `-v` marks only the first line of each block. Data for `-G` that has a blank in it needs `--data-urlencode`. It reads no `.curlrc` and refuses options it doesn't know.

## core

- `core` refuses options it doesn't know. `bench/core_check.py` makes random calls beside the macOS tools. `cut` and `uniq` end a last line that the file leaves open, as GNU's do.
- `core sort` orders fields, sizes and versions as GNU's does, by bytes whatever the locale. It has no `-g`, `-M`, `-d`, `-i`, `-m`, `-c` and `-o`. `sort -V` differs from macOS's in rare names.
- `core cat -n` counts each file by itself, as on macOS. `cat -v` shows letters beyond ASCII as `M-` and a sign, as with `LC_ALL=C`.
- `core column` has only `-t`, and takes several separators in a row for one. `core strings` reads all of a file and takes tabs for text, as GNU's does. `core comm` wants files sorted by their bytes and doesn't check it. `core tail` has no `-f`: `waitfor` waits for a line.
- `core ls -L` shows a link that leads nowhere as itself.
- `core rm` never removes `/`, `.`, `..`, the home folder or one above it.
- `core sha256sum -c` and its like read lists as GNU's do, but a line without a file name is never one of a list, and `b2sum` knows sums of 512 bits only.
- `core shasum` has no 224, 512224, 512256, `-U` and `-0`, and a list with one of those fails.

## gsh

`gsh` runs scripts for bash 5.2. It refuses what it doesn't know before it runs anything: expanding aliases, `compgen` with `-F`, `-C`, `-G` or `-o`, `complete`, `bind`, `enable`, `history`, `/dev/tcp`, `set -k`, `-t` and `-v`, `set +B` inside of anything, `shopt -s varredir_close`, `${x~}`, and a file number that no `ulimit -n` allows. It also refuses two commands with a `;` between them behind a here-document in `$( )`, because bash 5.2 loses that `;` and runs them as one. Text that only exists while the script runs, for `eval` or in a file for `source`, is checked at that moment: if something in it isn't known, none of it runs and the script ends with status 2. A mistake in such a text also means that none of it runs, where bash runs the lines before it. `bench/gsh_check.py` compares it with bash, also with random everyday scripts. Where it isn't like bash:

- Complaints have their own words, and don't name the script and the line.
- A script from standard input is read to its end first, so its commands can't read lines of it.
- bash keeps files of its own from number 10 on while a command has redirections, and a script can write to them or close them by accident. In `gsh` they aren't there, so 10 is what the script made it.
- Traps run at the same moments, but with nested `eval`, pipelines, `lastpipe` or `set -E` the one for ERR can run once more or less, and `$BASH_COMMAND`, `$PIPESTATUS`, `$FUNCNAME` and local variables in a trap can be those of the command around it, above all after an error or a signal inside of a function.
- `x=1 f` and `x=1 eval ...` where the function or the text itself exports, unsets, declares or makes read-only that same `x`: what is left of `x` behind it can differ, and so can an `x` that is a list or was declared with `-i`, `-l` or `-u`, which gets the plain text. References (`declare -n`) that lead to themselves or have no name yet.
- `set -o posix` changes the main things only: not the format of `trap`, `export -p` and `kill -l`, not lists in front of a command, and not every error that ends a POSIX shell.
- Jobs and signals: what a trap for CHLD counts, Ctrl+C that reaches only the shell or a part of it, lists of jobs under `set -m`, `trap -p` inside of a job, which doesn't show that Ctrl+C is ignored, and `wait -n`, `wait %+` and `wait` for the same job twice.
- `declare -p`, `set` and `hash` leave out `BASH_ALIASES`, `BASH_ARGC`, `BASH_ARGV`, `BASH_CMDS`, `BASH_LOADABLES_PATH`, `COMP_WORDBREAKS`, `HISTCMD` and, unless the script asks for it, `$_`. Names, values and `[ ]` that bash calls wrong can have another status, and a declaration that fails can leave another value. `compgen` gives files and commands sorted.
- File patterns: `GLOBIGNORE` with a `/` or for names that start with a dot, such names behind `@( )` and its like, characters by name as in `[[.period.]]`, and texts with bytes that are no UTF-8, which `gsh` takes for one character each. A file whose name is no UTF-8 can't be given to a program.
- An empty `IFS`, or one with letters in it, together with `${x-$@}`, `${*:-y}` or `${!list[@]}`.
- A mistake that bash only meets when it gets to that line, such as a quote or a `[` that never closes, is found before anything runs or at another moment.
- A wrong sum such as `n++ + )` is found before any of it is worked out, so `n` stays as it was. `let` with several sums, and `<( )` or `>( )` without commands or glued to a word.
- `$LINENO` behind a `$( )` of several lines.
- `=~` uses the C library's patterns, and those of `gabsed` for what C libraries see differently, such as `\b`, `\1` and `{,2}`. What POSIX leaves open, such as `\d` or `[[=ab=]]`, can be an error or not.
- And what no script should depend on, one by one: a `$( )` in the `[ ]` of a part of a sum that is passed over, as in `$((0 && a[$(cmd)]))`, which doesn't run, `cat &` in a `{ }` with its own input, numbers beyond 32 bits, `break` out of a `$( )`, `pushd` with too many folders, dates of more than 128 letters and the like.
- `hash` lists programs in the order they were first used. An `echo` that fails because of `trap '' PIPE` gives status 1 without a message.
- A signal that ends the shell while it waits to open a named pipe only counts once the pipe is open.
- Files that `exec` opens with a number from 3 on lie at 100 and up as long as only the shell has them, which `ls /proc/$$/fd` shows. Programs find them under their own number. With `ulimit -n 256`, as on macOS, about 120 of them fit, and in bash 245.
- It reads the script's own input from a pipe byte by byte, as bash does, because reading ahead could give two readers of one pipe the same lines. Only a `while read` loop that ends with the input and does nothing but change variables takes large pieces. Other loops go byte by byte there, which takes longer.
- It has no line editing, history or completion. Don't use it as `/bin/sh`.
