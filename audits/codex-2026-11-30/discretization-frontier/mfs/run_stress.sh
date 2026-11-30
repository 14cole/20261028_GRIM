#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$1; py=${PYTHON:-python}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for g in ellipse15 slender15; do
    for n in 128 256 512; do
        "$py" fresh.py shipping.py "$repo" "$g-$n" 2 "shipping/$g-$n-p2.out"
    done
    for m in radial confocal; do
        for n in 48 96 144; do
            for off in 0.12 0.30 0.55; do
                "$py" fresh.py run.py --placement "$m" "$g" "$n" "$off" "results/${g}_${m}_${n}_${off}.field"
            done
        done
    done
done
