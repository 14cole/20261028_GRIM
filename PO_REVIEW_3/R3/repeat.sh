#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
old=74a63159f82d4c92bb5e8c67fb76d7826c12a29f
if ! git cat-file -e "$old^{commit}" 2>/dev/null; then
    git fetch --depth=1 --no-tags https://github.com/14cole/20261028_GRIM.git "$old"
fi
git diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- ../../GRIM_Backend ../../tools/GHOST
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python reference.py
python modal.py
python comparison.py dense
python comparison.py po
python score.py
python plots.py
