#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
native="$GRIM_ROOT/tools/GHOST/ghost_backend/twod/assembly/native"
python -m ziglang version
python -m ziglang cc -target x86_64-windows-gnu -march=x86_64 -std=c99 -ffp-contract=off -O3 -shared -s "$native/phase.c" -o "$work/check.dll"
for file in "$native/ghost_phase.dll" "$work/check.dll"; do
    objdump -f "$file" | grep 'file format' | sed 's/.*file format/file format/'
    objdump -p "$file" | grep 'ghost_phase_sums'
done
