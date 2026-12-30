#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_13/R7
g++ -O3 -ffast-math -std=c++17 -shared -fPIC ../../PO_REVIEW_11/R1/rings.cpp -o "$work/rings.so"
python -B smooth.py "$work/rings.so"
g++ -O3 -std=c++17 -march=native -shared -fPIC ../R1/project.cpp -o "$work/proj.so"
for s in 346 246;do
    for f in 9995 9999 9999.5 10000 10001 10005;do
        python -B ../R1/field.py "$work/proj.so" "$s" "$f" "$work"
    done
    python -B scan.py "$work" "$s"
done
for s in 346 446;do python -B ../R1/field.py "$work/proj.so" "$s" 10000.028;done
python -B peak_az.py "$work"
python -B check.py generate
python -B check.py
