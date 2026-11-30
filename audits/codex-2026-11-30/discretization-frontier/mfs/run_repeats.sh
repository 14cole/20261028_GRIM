#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$1; py=${PYTHON:-python}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p repeats
# Match a peak-field target on the known smooth 5-GHz ellipse. GHOST receives
# an inscribed polygon of explicit fidelity; MFS receives the generating curve.
for trial in 1 2 3; do
    if test "$trial" = 2; then
        "$py" fresh.py shipping.py "$repo" ellipse-256 2 "repeats/ghost-$trial.out"
    fi
    "$py" fresh.py run.py ellipse 64 0.30 "repeats/mfs-$trial.out"
    if test "$trial" != 2; then
        "$py" fresh.py shipping.py "$repo" ellipse-256 2 "repeats/ghost-$trial.out"
    fi
done
