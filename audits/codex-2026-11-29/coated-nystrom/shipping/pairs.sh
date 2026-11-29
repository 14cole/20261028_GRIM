#!/bin/bash
set -eu
repo=${1:?provide GHOST checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rpt in 0 1; do
  for case_name in regular32 asymmetric near_gap; do
    angles="180"
    if [ "$case_name" = asymmetric ]; then angles="180 360"; fi
    for steps in $angles; do
      routes="dense compressed"
      if [ "$rpt" = 1 ]; then routes="compressed dense"; fi
      for route in $routes; do
        file="results/${case_name}_${route}_${steps}_r${rpt}.json"
        if [ ! -f "$file" ]; then taskset -c "${CPU:-4}" python run.py "$repo" "$case_name" "$route" "$steps" "$rpt"; fi
      done
    done
  done
done
for case_name in regular32 asymmetric near_gap; do
  for route in dense compressed; do
    taskset -c "${CPU:-4}" python run.py "$repo" "$case_name" "$route" 180 9 --trace
  done
done
