#!/bin/bash
# Builds the tools for Linux on x86-64 as small static files: linux.sh OUT_FOLDER [TOOL]...
#
# Blood writes LLVM IR, clang and lld link it against musl as one piece. A program that loads no C library starts sooner.
# Needs Blood 0.0.20, clang 16 or newer, lld and musl-dev. The binaries need a processor with AVX2.
set -eu
out=$(realpath -m "$1"); shift; cd "$(dirname "$0")"; mkdir -p "$out"
[ $# -gt 0 ] || set -- $(cd tools && for t in *; do case $t in procs|fetch|ghlook) ;; *) echo "$t";; esac; done)
m=${MUSL:-/usr/lib/x86_64-linux-musl}
for tool; do
  w=$(mktemp -d)
  blood build "$tool.main" --emit ir -o "$w/ir" > /dev/null
  cflags=$(sed -n 's/^cflags: //p' "$w/ir/MANIFEST.txt" | sed 's/-fPIC/-fno-pic/')
  # The runtime's crash reporter costs seven system calls per start. A crash still ends the program.
  sed -i '/^@llvm.global_ctors = /d' "$w"/ir/*.ll
  mkdir "$w/o"
  printf '%s\n' "$w"/ir/*.ll | xargs -P 6 -I{} sh -c 'clang -c '"$cflags"' -march=x86-64-v3 -flto=full "$1" -o "$2/$(basename "$1").o"' _ {} "$w/o"
  clang -O2 -march=x86-64-v3 -flto=full -fuse-ld=lld -static -nostdlib -Wl,--gc-sections,-O2,-s,--build-id=none,-z,norelro,-z,noseparate-code \
    "$m/crt1.o" "$m/crti.o" "$w"/o/*.o "$m/libc.a" "$(clang --print-libgcc-file-name)" "$m/crtn.o" -o "$out/$tool"
  rm -rf "$w"; echo "$tool $(stat -c %s "$out/$tool")"
done
