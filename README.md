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
| Finding text and files | `look` `gabgrep` `files` `pick` `loc` `weigh` |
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
  <img src="docs/numbers-light.svg" width="760" alt="Bars for ten jobs, with gabtools beside the usual tools and those of Blood's own repository. gabtools has the shortest bar in all ten, such as 5.1 ms for searching a 36 MB file, beside 16.5 ms for ripgrep, and 4.7 ms for finding files by name, beside 10.5 ms for fd.">
</picture>

Compared on Linux with the usual tools, such as ripgrep, jq and GNU's, and with those of [Blood's own repository](https://github.com/anomalyco/blood), gabtools is fastest in 96 of 100 jobs, level in 2 and behind in 2. [All numbers](docs/numbers.md) has every job and how it was measured. On a Mac the tools start more slowly.

## Licence

[MIT](LICENSE). The Linux build of `fetch` contains other projects' code: see [THIRD-PARTY.md](THIRD-PARTY.md).
