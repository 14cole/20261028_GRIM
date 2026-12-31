#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$1
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -march=native -std=c++17 -shared -fPIC ../../PO_REVIEW_14/R5/inside.cpp -o "$work/inside.so"
for f in center low high; do
    date -u
    python -Bu solve18.py "$work" build "$f"
    python -Bu solve18.py "$work" solve "$f"
done
date -u
