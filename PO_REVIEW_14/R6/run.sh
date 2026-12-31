#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -march=native -std=c++17 -shared -fPIC ../R5/inside.cpp -o "$work/inside.so"
g++ -O3 -ffast-math -std=c++17 -shared -fPIC ../../PO_REVIEW_11/R1/rings.cpp -o "$work/rings.so"
python -B cone.py "$work" build
python -B cone.py "$work" test
python -B matched.py "$work"
for name in cone matched;do
    for mode in plain inside;do python -B cost.py "$work" "$name" "$mode";done
done
for grade in 8 12;do python -B magcone.py "$work/rings.so" "$grade";done
python -B check.py generate
python -B check.py
