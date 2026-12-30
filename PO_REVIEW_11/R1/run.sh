#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
lib="$work/rings.so"
g++ -O3 -ffast-math -std=c++17 -fPIC -shared rings.cpp -o "$lib"
for x in .046 .1016;do
    python -B magnetic.py "ball${x}_6.npz" "$lib" "$x" 10 6 .8 2 36
    python -B magnetic.py "ball${x}_8.npz" "$lib" "$x" 10 8 .6 2 36
done
python -B magnetic.py coarse.npz "$lib" hull 10 6 .8 3 36
python -B magnetic.py medium.npz "$lib" hull 10 8 .82 4 36
python -B magnetic.py fine.npz "$lib" hull 10 8 .68 5 36
for g in 8 12 16;do python -B magnetic.py "rim$g.npz" "$lib" hull 10 8 .82 "$g" 36;done
python -B magnetic.py audit.npz "$lib" hull 10 8 .82 12 38 20 15 72 192
for f in 3 5;do
    for g in 4 12;do python -B magnetic.py "lower${f}_${g}.npz" "$lib" hull "$f" 8 .82 "$g" 24;done
done
python -B check.py generate
python -B check.py
