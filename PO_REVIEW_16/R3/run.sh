#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -march=native -std=c++17 -shared -fPIC ../../PO_REVIEW_14/R5/inside.cpp -o "$work/inside.so"
for name in A_compact B_compact A_F871 B_F871 A_S24 B_S24; do
    python -B half.py "$work" build "$name"
    python -B half.py "$work" solve "$name"
done
python -B check.py generate
python -B check.py
