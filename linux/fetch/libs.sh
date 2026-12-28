#!/bin/bash
# Builds what `fetch` has built in on Linux, and prints the files to link: libcurl, AWS-LC for https and zlib for --compressed.
#
# To update one, for example after a security fix:
#   1. Set its version and SHA-256 here. The sum is in the release on GitHub, or for AWS-LC that of the source archive.
#   2. Bump fetch's version, run ./linux.sh FOLDER fetch and look at FOLDER/fetch --version.
#   3. Run FETCH=FOLDER/fetch python3 bench/fetch_check.py, and correct the versions in THIRD-PARTY.md.
# Fixes are announced at https://curl.se/docs/security.html, https://github.com/aws/aws-lc/security/advisories and
# https://github.com/madler/zlib/releases.
set -euo pipefail
CURL=8.24.0  CURL_SHA256=fc2186817a3966cc99567da5d7284bcd5ed0538d654a634f666ebeeeebe4b174
AWSLC=5.19.0 AWSLC_SHA256=c11806b5b53c781916d31e1e966ba68ee76d5c3ec30e0b11fab25702736a2929
ZLIB=1.4     ZLIB_SHA256=4f11c512053d7bab8d9e9b89bde3575add3e4c50a383b42ef6cb837035fc5a7c

for t in clang lld cmake ninja curl sha256sum flock; do command -v $t > /dev/null || { echo "linux/fetch/libs.sh: fetch needs $t to build" >&2; exit 1; }; done
g=x86_64-linux-gnu l=${MUSL:-/usr/lib/x86_64-linux-musl} m=${MUSL_INCLUDE:-/usr/include/x86_64-linux-musl}
r=$(clang --print-resource-dir)/include; v=$(ls /usr/include/c++ | sort -V | tail -1)
# The result is kept until this file, the compiler or the C library changes.
key=$(cat "$0" "$l/libc.a" <(clang --version) | sha256sum | cut -c1-16)
home=${FETCH_LIBS:-$HOME/.cache/gabtools/fetch-libs}; out=$home/$key; mkdir -p "$home"
exec 9> "$home/lock"; flock 9
if [ ! -d "$out" ]; then
  w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
  get() { curl -fsSL --proto =https --retry 3 "$3" -o "$w/$1.tar"; echo "$2  $w/$1.tar" | sha256sum -c - > /dev/null; mkdir "$w/$1"; tar xf "$w/$1.tar" -C "$w/$1" --strip-components=1; }
  get curl $CURL_SHA256 "https://curl.se/download/curl-$CURL.tar.xz" & a=$!
  get zlib $ZLIB_SHA256 "https://github.com/madler/zlib/releases/download/v$ZLIB/zlib-$ZLIB.tar.xz" & b=$!
  get aws-lc $AWSLC_SHA256 "https://github.com/aws/aws-lc/archive/refs/tags/v$AWSLC.tar.gz"
  wait $a; wait $b

  # Compilers for musl, with the kernel's headers but none of glibc's. AWS-LC has C++ in it that needs only headers. GNU's
  # expect glibc and ask it for two things that musl lacks.
  mkdir "$w/shim" "$w/linux"
  ln -s /usr/include/linux /usr/include/asm-generic "$w/linux/"; ln -s /usr/include/$g/asm "$w/linux/asm"
  printf '#include_next <features.h>\n#undef __GLIBC_PREREQ\n#define __GLIBC_PREREQ(a, b) 0\n#define __locale_t locale_t\n' > "$w/shim/features.h"
  flags="-march=x86-64-v3 -O2 -fPIC -ffunction-sections -fdata-sections -fstack-protector-strong -ffile-prefix-map=$w=."
  inc="-isystem $r -isystem $m -isystem $w/linux"
  cat > "$w/cc" <<X
#!/bin/sh
for a; do case \$a in -c|-E|-S) exec clang $flags -nostdinc $inc "\$@";; esac; done
exec clang $flags -nostdinc $inc -fuse-ld=lld -static-pie -nostdlib $l/rcrt1.o $l/crti.o "\$@" $l/libc.a $(clang --print-libgcc-file-name) $l/crtn.o
X
  cat > "$w/c++" <<X
#!/bin/sh
exec clang++ $flags -nostdinc -nostdinc++ -isystem $w/shim -isystem /usr/include/c++/$v -isystem /usr/include/$g/c++/$v $inc "\$@"
X
  chmod +x "$w/cc" "$w/c++"; export CC=$w/cc CXX=$w/c++
  make() { # NAME CMAKE_OPTION...
    local n=$1; shift
    { cmake -GNinja -S "$w/$n" -B "$w/$n-build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$w/out" -DCMAKE_INSTALL_LIBDIR=lib -DBUILD_SHARED_LIBS=OFF -DBUILD_TESTING=OFF "$@" &&
      ninja -C "$w/$n-build" install; } > "$w/$n.log" 2>&1 || { tail -n 30 "$w/$n.log" >&2; return 1; }
  }
  make zlib -DZLIB_BUILD_TESTING=OFF -DZLIB_BUILD_SHARED=OFF & a=$!
  # Random numbers come from the kernel. The second source times the processor at every start and is there for FIPS.
  make aws-lc -DBUILD_TOOL=OFF -DDISABLE_GO=ON -DDISABLE_PERL=ON -DDISABLE_CPU_JITTER_ENTROPY=ON -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY
  wait $a
  # http and https only, over HTTP/1.1: one request gains nothing from HTTP/2, and its library would be more to keep safe.
  # No list of authorities is built in, so without one from trust.blood every certificate is refused.
  off=$(for x in ALTSVC AWS BEARER_AUTH COOKIES DIGEST_AUTH DOH HEADERS_API HSTS KERBEROS_AUTH NEGOTIATE_AUTH NETRC NTLM WEBSOCKETS; do echo "-DCURL_DISABLE_$x=ON"; done)
  make curl -DCMAKE_PREFIX_PATH="$w/out" -DOPENSSL_ROOT_DIR="$w/out" -DOPENSSL_USE_STATIC_LIBS=ON -DZLIB_ROOT="$w/out" -DZLIB_USE_STATIC_LIBS=ON \
    -DBUILD_CURL_EXE=OFF -DBUILD_STATIC_LIBS=ON -DBUILD_LIBCURL_DOCS=OFF -DBUILD_MISC_DOCS=OFF -DENABLE_CURL_MANUAL=OFF -DHTTP_ONLY=ON -DCURL_USE_OPENSSL=ON -DCURL_ZLIB=ON \
    -DCURL_BROTLI=OFF -DCURL_ZSTD=OFF -DUSE_NGHTTP2=OFF -DUSE_LIBIDN2=OFF -DCURL_USE_LIBPSL=OFF -DCURL_USE_LIBSSH2=OFF -DCURL_USE_PKGCONFIG=OFF -DENABLE_UNIX_SOCKETS=OFF \
    -DENABLE_THREADED_RESOLVER=ON -DCURL_CA_BUNDLE=none -DCURL_CA_PATH=none $off
  # The folder gets its name only once all of it is there.
  mkdir "$w/done"; cp "$w"/out/lib/lib{curl,ssl,crypto,z}.a "$w/done/"; cp -r "$w/done" "$home/new.$$"; mv "$home/new.$$" "$out"
fi
echo "$out/libcurl.a $out/libssl.a $out/libcrypto.a $out/libz.a"
