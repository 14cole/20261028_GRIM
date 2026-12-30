#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bash ../../R1/prepare.sh "$work"
for pair in pack:pack combined:both; do
    g++ -I"$work" -O3 -march=native -fopenmp -std=c++17 -shared -fPIC "../../R1/large/${pair%:*}.cpp" -o "$work/${pair#*:}.so"
done
for i in 1012 372 52; do
    if [[ $i == 1012 ]]; then cuts="50 37"; else cuts="65 50"; fi
    for mm in $cuts; do python -B solve.py "$work" "$i" "$mm"; done
done
python -B plain.py
python -B score.py
