#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_13/R2
g++ -O3 -ffast-math -std=c++17 -shared -fPIC ../../PO_REVIEW_11/R1/rings.cpp -o "$work/rings.so"
python -B modes.py "$work/rings.so" 16
python -B ghost.py 12
python -B check.py generate
python -B check.py
