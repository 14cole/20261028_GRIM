#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for c in core outer7 minus plus; do
 for n in -6 -12 -20 0 16 36; do
  for t in 0.001 0.0001; do
   taskset -c "${CPU:-2}" python trial.py "$1" "$c" "$n" "$t"
  done
 done
done
