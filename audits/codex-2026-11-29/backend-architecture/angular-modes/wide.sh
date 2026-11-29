#!/bin/bash
set -eu
repo=${1:?Supply GHOST checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rep in 0 1 2; do
  for case_name in wide_sector wide_full; do
    routes="off auto on modal"
    if [ "$rep" = 1 ]; then routes="modal on auto off"; fi
    if [ "$rep" = 2 ]; then routes="auto modal off on"; fi
    for route in $routes; do
      taskset -c "${CPU:-4}" python probe.py "$repo" --case "$case_name" --route "$route" --repeat "$rep"
    done
  done
done
