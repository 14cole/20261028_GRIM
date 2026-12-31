#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
g++ -Ofast -fPIC -march=native -std=c++17 -shared facets.cpp -o "$work/f.so"
python -B solve.py "$work/f.so" ball12 10000 33 3 7
for n in 48 96 144;do python -B solve.py "$work/f.so" ball$n 10000 33 4 8;done
for f in 10000 10000.028;do
    python -B solve.py "$work/f.so" wall "$f" 11 3 7
    python -B solve.py "$work/f.so" wall "$f" 33 3 7
    python -B solve.py "$work/f.so" wall6 "$f" 33 3 7
done
python -B solve.py "$work/f.so" wall 10000 33 4 9
python -B check.py generate
python -B check.py
