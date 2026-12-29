#!/bin/bash
# Builds the tools for Linux on x86-64 as small static files: linux.sh OUT_FOLDER [TOOL]...
#
# Blood writes LLVM IR, clang and lld link it against musl as one piece. A program that loads no C library starts sooner.
# Needs Blood 0.0.26, clang 16 or newer, lld and musl-dev. The binaries need a processor with AVX2. `fetch` also needs cmake,
# ninja, the headers of a C++ library, and the network the first time, to build the libraries in linux/fetch/libs.sh.
set -eu
out=$(realpath -m "$1"); shift; cd "$(dirname "$0")"; mkdir -p "$out"
[ $# -gt 0 ] || set -- $(cd tools && for t in *; do case $t in ghlook) ;; *) echo "$t";; esac; done)
m=${MUSL:-/usr/lib/x86_64-linux-musl}; runtime=$(clang --print-libgcc-file-name)
own=$(mktemp -d); trap 'rm -rf "$own"' EXIT
clang -O2 -Wall -static -nostdlib -fno-stack-protector -idirafter /usr/include/x86_64-linux-musl "$m/crt1.o" "$m/crti.o" linux/steps.c "$m/libc.a" "$runtime" "$m/crtn.o" -fuse-ld=lld -o "$own/steps"
for tool; do
  # `fetch` reads what strangers send, so its addresses change at every start and its tables are read-only after that.
  pic=-fno-pic crt=crt1.o libs="" link="-static -Wl,-z,norelro"
  [ "$tool" != fetch ] || { libs=$(linux/fetch/libs.sh); pic=-fPIC crt=rcrt1.o link="-static-pie -Wl,-z,relro,-z,now,--pack-dyn-relocs=relr"; }
  w=$(mktemp -d)
  blood build "$tool.main" --emit ir -o "$w/ir" > /dev/null
  cflags=$(sed -n 's/^cflags: //p' "$w/ir/MANIFEST.txt" | sed "s/-fPIC/$pic/")
  # The runtime's crash reporter costs seven system calls per start. A crash still ends the program.
  sed -i '/^@llvm.global_ctors = /d' "$w"/ir/*.ll
  # The runtime's block cache reads the environment and maps 2 MB before the first allocation. memory.c does its work,
  # so start with it settled as BLOOD_RT_NOCACHE=1 would leave it.
  # The flags are the first word: 1 << 31 says they are settled, 1 << 29 turns the cache off.
  grep -q '^@__blood_rt_tls = .* global \[512 x i8\] zeroinitializer, ' "$w"/ir/*-rt.ll || { echo "linux.sh: the runtime's thread state moved" >&2; exit 1; }
  sed -i '/^@__blood_rt_tls = /s/\[512 x i8\] zeroinitializer/{ i64, [504 x i8] } { i64 2684354560, [504 x i8] zeroinitializer }/' "$w"/ir/*-rt.ll
  mkdir "$w/o"
  # Without -fno-builtin, clang would turn the copying into a call to itself.
  clang -c -O2 -march=x86-64-v3 -fno-builtin $pic -fno-stack-protector -Wall -idirafter /usr/include/x86_64-linux-musl linux/memory.c -o "$w/o/memory.o"
  printf '%s\n' "$w"/ir/*.ll | xargs -P 6 -I{} sh -c 'clang -c '"$cflags"' -march=x86-64-v3 -flto=full "$1" -o "$2/$(basename "$1").o"' _ {} "$w/o"
  # Links these objects as one program: join OUT [OPTION]... -- OBJECT...
  join() {
    local to=$1 more=(); shift
    while [ "$1" != -- ]; do more+=("$1"); shift; done; shift
    clang -O2 -march=x86-64-v3 -flto=full -fuse-ld=lld $link -nostdlib -Wl,--gc-sections,-O2,--build-id=none,-z,noseparate-code \
      "${more[@]}" "$m/$crt" "$m/crti.o" "$@" $libs "$m/libc.a" "$runtime" "$m/crtn.o" -o "$to"
  }
  if [ "$tool" = fetch ]; then
    # Its addresses change, so steps.c couldn't tell where it is.
    join "$out/$tool" -Wl,-s -- "$w"/o/*.o
    rm -rf "$w"; echo "$tool $(stat -c %s "$out/$tool")"; continue
  fi
  # Once to see which functions a start needs, and again with those side by side. What the first made of Blood's part is
  # kept for the second, since that takes nearly all of the time.
  join "$w/first" -Wl,-plugin-opt=save-temps -- "$w"/o/*.o
  { sed -n "s/^$tool //p" linux/starts.txt | grep . || echo --help; } > "$w/starts"
  # In a folder of its own, since some of them write or remove files.
  mkdir "$w/room"; cp -r README.md LICENSE linux "$w/room/"
  (cd "$w/room"; while read -a words; do "$own/steps" "$w/first" "${words[@]}" || echo "linux.sh: $tool can't be watched, so it starts a little slower" >&2; done) < "$w/starts" > "$w/places"
  nm -n --defined-only "$w/first" | awk '$2 ~ /[tTwW]/' > "$w/names"
  # Both files hold addresses of 16 digits. The x keeps awk from taking one such as 219e00 for a number.
  awk 'NR == FNR { at[++n] = "x" $1; name[n] = $3; next }
    n { lo = 1; hi = n; while (lo < hi) { mid = int((lo + hi + 1) / 2); if (at[mid] <= "x" $1) lo = mid; else hi = mid - 1 }
        if (!seen[name[lo]]++) print name[lo] }' "$w/names" "$w/places" > "$w/order"
  join "$out/$tool" "-Wl,-s,--symbol-ordering-file=$w/order,--no-warn-symbol-ordering" -- "$w/first.lto.o" "$w/o/memory.o"
  rm -rf "$w"; echo "$tool $(stat -c %s "$out/$tool")"
done
