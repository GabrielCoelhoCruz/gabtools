#!/bin/sh
# Builds every tool and links it into ~/.local/bin. Needs Blood. Run it again after a change.
set -eu
cd "$(dirname "$0")"
mkdir -p bin "$HOME/.local/bin"
for dir in tools/*/; do
  tool=$(basename "$dir")
  blood build "$tool.main" -o "bin/$tool"
  link="$HOME/.local/bin/$tool"
  if [ -e "$link" ] && [ ! -L "$link" ]; then echo "left alone: $link is not a link" >&2; continue; fi
  ln -sfn "$PWD/bin/$tool" "$link"
done
