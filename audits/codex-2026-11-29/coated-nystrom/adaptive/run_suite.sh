#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run() {
  local scene=$1 tol=$2 count=$3 name=$4
  shift 4
  taskset -c 0 python adaptive_run.py "../fixtures/$scene.json" "results/$name" --target "$tol" --angles "$count" "$@"
}
# An intentionally low cap provides only one difference, even if already tiny.
run asymmetric 1e-3 180 asymmetric_low --max-levels 2
for tol in 1e-3 1e-4; do
 for scene in asymmetric near_gap regular32; do
  run "$scene" "$tol" 180 "${scene}_${tol}_r1"
 done
done
