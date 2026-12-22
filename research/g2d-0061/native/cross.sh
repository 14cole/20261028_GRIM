#!/bin/sh
# Isolated ABI check, no native Windows execution.
set -eu
out="$1"
for name in panels moments; do
    "$ZIG" cc -target x86_64-windows-gnu -O3 -std=c11 -shared -ffp-contract=off -Wl,--export-all-symbols "$(dirname "$0")/$name.c" -o "$out/lib$name.dll"
done
