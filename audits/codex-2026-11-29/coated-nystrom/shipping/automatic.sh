#!/bin/bash
set -eu
repo=${1:?provide GHOST checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rpt in 0 1; do
 for case_name in asymmetric near_gap regular32; do
  for angles in 180 360; do
   if [ "$case_name" != asymmetric ] && [ "$angles" != 180 ]; then continue; fi
   taskset -c "${CPU:-4}" python run.py "$repo" "$case_name" automatic "$angles" "$rpt"
  done
 done
done
