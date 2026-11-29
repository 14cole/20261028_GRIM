#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root=$1
for rep in 1 2 3; do
  if [[ "$rep" == 2 ]]; then order='ny ghost'; else order='ghost ny'; fi
  for case in polygon slot; do
    for tol in 4 5; do
      for method in $order; do
        case "$case-$tol-$method" in
          polygon-4-ghost) n=4; d=0;;
          polygon-4-ny) n=6; d=0;;
          polygon-5-ghost) n=16; d=0;;
          polygon-5-ny) n=6; d=3;;
          slot-4-ghost) n=64; d=0;;
          slot-4-ny) n=6; d=5;;
          slot-5-ghost) n=128; d=0;;
          slot-5-ny) n=6; d=7;;
        esac
        taskset -c 0 python run.py "$root" "$case" "$method" "$n" "$d" "runs/$case-$tol-$method-$rep"
      done
    done
  done
done
