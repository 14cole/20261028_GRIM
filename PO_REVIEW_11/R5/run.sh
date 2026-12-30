#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
g++ -std=c++17 -O3 -ffast-math -shared -fPIC ../R1/rings.cpp -o "$work/rings.so"
patch -s -o "$work/one.cpp" ../R1/rings.cpp < one.diff
g++ -std=c++17 -O3 -ffast-math -shared -fPIC "$work/one.cpp" -o "$work/one.so"
for f in 10 9.95 10.05;do python -B one.py "$work/one.so" "$f";done
for g in 12 8;do
    python -B ../R1/magnetic.py "mag_9.95_$g.npz" "$work/rings.so" hull 9.95 8 .8159 "$g" 36
    python -B ../R1/magnetic.py "mag_10.05_$g.npz" "$work/rings.so" hull 10.05 8 .8241 "$g" 36
done
python -B check.py generate
python -B check.py
