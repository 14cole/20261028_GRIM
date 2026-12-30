#!/usr/bin/env bash
# Run from anywhere inside the review checkout. The published F4 code is an input.
set -euo pipefail
cd "$(dirname "$0")"
old=74a63159f82d4c92bb5e8c67fb76d7826c12a29f
if ! git cat-file -e "$old^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$old"
fi
git diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- ../../GRIM_Backend ../../tools/GHOST
export PYTHONDONTWRITEBYTECODE=1
python block.py
python annulus.py
python analyze.py
