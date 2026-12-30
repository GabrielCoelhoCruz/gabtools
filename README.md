# gabtools

Small command line tools for working with coding agents, written in [Blood](https://blood-lang.org). They run on macOS and Linux. Most do the job of a longer command and print a short answer.

```sh
look useState src                # matching lines, a few from each file
look src/app.ts:10-40            # these lines of a file
gitlook                          # branch, changes and last commits
ghlook 42                        # a pull request: failed checks, reviews, open threads
waitfor 'passed|FAIL' test.log   # ends when a line matches
procs :3000                      # who listens on this port
```

## Install

You need Blood 0.0.26.

```sh
git clone https://github.com/GabrielCoelhoCruz/gabtools
cd gabtools
./install.sh
```

This builds the tools and links them into `~/.local/bin`, so keep the folder. On Linux x86-64, `./linux.sh FOLDER` builds static files that start faster. [Build and test](docs/development.md) says what each build needs.

## Tools

| For | Tools |
|---|---|
| Finding text and files | `look` `files` `pick` `loc` `weigh` |
| Git and pull requests | `gitlook` `ghlook` `dif` `gabpatch` |
| Programs and waiting | `procs` `waitfor` `race` `onbox` |
| JSON, CSV, TOML and SQLite | `jslook` `gabjq` `gabcsv` `gabtoml` `gabsql` |
| Text and numbers | `gabsed` `gabawk` `tally` `nums` `gabcat` `gabmd` |
| Everything else | `core` `gsh` `fetch` `shrink` `img` `agentstat` |

[All tools](docs/tools.md) says what each one does and which command it replaces. Each also has `--help`.

They are not exact copies of the usual commands. `gsh` runs bash scripts, but don't use it as `/bin/sh`. Read [Known differences](docs/differences.md) before you put one in a script.

## Speed

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" width="760" alt="Bars for ten jobs. gabtools is fastest at searching a 36 MB file, 5.2 ms beside 17.8 ms for ripgrep, at searching 40 small files, replacing with a pattern, counting by a field, joining two SQLite tables, turning Markdown into HTML, sorting words and counting to 300,000 in a shell. Maria's tools are a little faster at finding files by name and at taking one field of each JSON record.">
</picture>

On Linux, gabtools is fastest in 77 of 100 jobs, level in 9 and behind in 14. All 14 are behind [Maria's tools](https://github.com/maria-rcks). [All numbers](docs/numbers.md) has every job and how it was measured. On a Mac the tools start more slowly.

## Licence

[MIT](LICENSE). The Linux build of `fetch` contains other projects' code: see [THIRD-PARTY.md](THIRD-PARTY.md).
