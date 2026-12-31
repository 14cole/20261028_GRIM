#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -march=native -std=c++17 -shared -fPIC ../../PO_REVIEW_14/R5/inside.cpp -o "$work/inside.so"
for tag in standard swept fine fineB;do
    python -B ../R2/model.py "$work" "$tag"
    python -B ../R2/connected.py "$work" "$tag"
done
python -B check.py generate
python -B check.py
