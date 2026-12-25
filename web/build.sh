#!/bin/sh
# Builds webcount.wasm and runs it in Node beside the system's `wc`. Needs Node, and wasm-ld (or $BLOOD_WASM_LD).
set -eu
cd "$(dirname "$0")/.."
mkdir -p bin
blood build webcount.webcount --target wasm32-unknown-unknown --emit cdylib -o bin/webcount.wasm
node web/check.mjs bin/webcount.wasm README.md
