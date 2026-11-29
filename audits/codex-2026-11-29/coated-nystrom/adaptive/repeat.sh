#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run(){ taskset -c 0 python adaptive_run.py "../fixtures/$1.json" "results/$4" --target "$2" --angles "$3" "${@:5}"; }
for tol in 1e-4 1e-3; do
 for scene in regular32 near_gap asymmetric; do
  run "$scene" "$tol" 180 "${scene}_${tol}_r2"
 done
done
run asymmetric 1e-3 360 asymmetric_1e-3_360_r1
run asymmetric 1e-4 360 asymmetric_1e-4_360_r1
run near_gap 1e-4 180 near_gap_resource_limit --max-unknowns 200
