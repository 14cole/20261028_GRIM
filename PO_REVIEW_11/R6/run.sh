#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_11/R6
g++ -O3 -ffast-math -std=c++17 -shared -fPIC ../R1/rings.cpp -o "$work/rings.so"
for f in 9.999 10.001;do python -B solve.py "$f";done
for f in 9.999 10.001;do python -B solve.py "$f" "$work/rings.so";done
python -B check.py generate
python -B check.py
python -B ../R1/magnetic.py finer.npz "$work/rings.so" hull 10.001 8 .820082 16 32
python -B ../R1/magnetic.py order.npz "$work/rings.so" hull 10.001 10 1.0001 12 32 18 13 68 192
python -B ../R1/magnetic.py tip20.npz "$work/rings.so" hull 10.001 8 .820082 20 32
python -B ../R1/magnetic.py order16.npz "$work/rings.so" hull 10.001 10 1.0001 16 32 18 13 68 192
python -B refine.py generate
python -B refine.py
