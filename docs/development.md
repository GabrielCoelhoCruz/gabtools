# Build and test

[Back to the README](../README.md).

## Mac

`./install.sh` builds the tools and links them into `~/.local/bin`. Run it again after a change.

## Linux

For Linux on x86-64, `./linux.sh FOLDER` builds small static files that start faster, of every tool but `ghlook`; it needs Blood 0.0.26, clang, lld and musl. `fetch` also needs cmake, ninja, the headers of a C++ library and, the first time, the network: `linux/fetch/libs.sh` builds libcurl, AWS-LC and zlib from pinned sources. A security fix in one of them needs a new build; that file says how, and `fetch --version` shows what is inside.

`./install.sh` on Linux uses the system's libcurl instead and needs `libcurl4-openssl-dev` or the like.

## WebAssembly

`web/build.sh` builds the WebAssembly module and needs `brew install lld`.

## Work on it

`blood test && blood check && blood lint`, then `bench/core_check.py` (again with `BIG=80000` for the parallel code), the other `bench/*_check.py` (`spot_check.py` needs `rg`, `pylook_check.py` reads the library of the Python that runs it, `tree_check.py` needs a folder, and `agentstat_check.py` only prints the reference that `bench/bench.py` compares with). `lib/lines` reads, splits and sorts large texts on all cores. `lib/tree` walks folders, with every worker working as it goes. `lib/clock` writes and reads dates. `lib/posix` has the regular expressions of `sed`, `awk` and `grep`. `bench/dif_check.py` needs GNU diff; for a machine without it, `RECORD=FILE` on one that has it writes down the answers and `ANSWERS=FILE` compares with them. `linux/memory.c` is the memory for the static build, and `linux/steps.c` finds the functions that a start needs, which `linux.sh` puts next to each other. `bench/three.py --json FILE` runs the race on Linux, and `bench/chart.py FILE` draws the charts and pages in `docs` from it. It takes when and where the race ran from `FILE` with the ending `.about.json`. `bench/page.html` is the page without its numbers, `bench/record.py` records the commands that it shows, and `docs/preview.jpg`, its picture for shared links, is its first screen at 1200x630. `bench/pylook_library.py` writes `tools/pylook/library.blood` from the stubs of typeshed.
