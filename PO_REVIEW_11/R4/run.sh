#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
mkdir -p "$work/direct" "$work/mirror"
bash ../../PO_REVIEW_9/R1/build.sh "$work/direct"
g++ -std=c++17 -O3 -march=native -fPIC -shared mirror.cpp -o "$work/mirror/panels.so"
python -B audit.py "$work/mirror"
for n in 20 32;do
    for rule in 346 256 248;do
        python -B solve.py "$work/direct/enhanced" "$n" "$rule"
    done
    for rule in 246 346 146 446 546;do
        python -B order.py "$work/mirror" "$n" "$rule"
    done
done
python -B check.py generate
python -B check.py
