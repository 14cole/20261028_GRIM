#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
src=74a63159f82d4c92bb5e8c67fb76d7826c12a29f
git -C "$repo" diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- GRIM_Backend tools/GHOST
if ! git -C "$repo" cat-file -e "$src^{commit}" 2>/dev/null; then
    git -C "$repo" fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$src"
fi
out=$1
mkdir -p "$out"
git -C "$repo" archive "$src" PO_SOLVER_CROSS_REVIEW/followup/maxwell | tar -xf - -C "$out" --strip-components=3
for stem in kernel orbit magnetic; do
    g++ -O3 -march=native -std=c++17 -fPIC -shared "$out/$stem.cpp" -o "$out/$stem.so"
done
