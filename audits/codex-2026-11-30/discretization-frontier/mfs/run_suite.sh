#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p results
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for shape in pair close coated thin polygon; do
    for n in 24 48 80 120; do
        for off in 0.12 0.30; do
            "${PYTHON:-python}" fresh.py run.py "$shape" "$n" "$off" "results/${shape}_${n}_${off}.field"
        done
    done
done
