#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for n in 6 12; do
 for ratio in 1 0.5 0.22; do
   taskset -c "${CPU:-2}" python run.py "$checkout" gap_aligned "$n" "$ratio" 3 dense 0
 done
done
