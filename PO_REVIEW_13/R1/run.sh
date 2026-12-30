#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" TMPDIR="$work"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -std=c++17 -march=native -fPIC -shared project.cpp -o "$work/proj.so"
python -B audit.py "$work/proj.so" "$work/enhanced"
for s in 246 346 446 546;do python -B field.py "$work/proj.so" "$s" 10000;done
python -B check.py generate
python -B check.py
