#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for rep in 1 2; do
  for case in asymmetric near_gap; do
    taskset -c 0 python native_io.py "$1" "../fixtures/${case}_auto.geo" "native/${case}_r$rep" --frequency-ghz 2.5 --target 1e-3
  done
done
