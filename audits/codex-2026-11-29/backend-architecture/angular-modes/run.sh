#!/bin/bash
set -eu
repo=${1:?Supply GHOST checkout}
cpu=${CPU:-4}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rep in 0 1 2; do
  for case_name in small_full large_sector large_full small_sector; do
    routes="off auto on modal"
    if [ "$rep" = 1 ]; then routes="modal on auto off"; fi
    if [ "$rep" = 2 ]; then routes="auto modal off on"; fi
    for route in $routes; do
      taskset -c "$cpu" python probe.py "$repo" --case "$case_name" --route "$route" --repeat "$rep"
    done
  done
done
taskset -c "$cpu" python probe.py "$repo" --case large_full --route modal9
