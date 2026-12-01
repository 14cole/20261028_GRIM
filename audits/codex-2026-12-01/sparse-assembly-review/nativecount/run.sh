#!/bin/bash
set -eu
cd "$(dirname "$0")"
: "${SPARSE_STUDY:?}" "${GRIM_ROOT:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NESTED_G_ANC=256 NESTED_DELTA=0.05
py=${PYTHON:-python}
cpu=${BENCH_CPU:-0}
for mode in shipping nested; do
 taskset -c "$cpu" "$py" measure.py "$mode" "$SPARSE_STUDY/inputs/two_shells.geo" 10 0 "results/shells_$mode" > "results/shells_$mode.log" 2>&1
done
for mode in shipping nested; do
 taskset -c "$cpu" "$py" measure.py "$mode" mixed 12 40 "results/mixed_$mode" > "results/mixed_$mode.log" 2>&1
done
