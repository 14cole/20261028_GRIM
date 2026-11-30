#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
out=${1:?new output directory}
mkdir "$out"
for case in asymmetric near_gap; do
   for route in contrast surface surface-svd; do
       python run.py "$case" 72 fitted "$out/${case}-${route}" --rhs "$route"
   done
   for ppw in 144 192; do
       python run.py "$case" "$ppw" fitted "$out/${case}-${ppw}" --rhs surface-svd --shift 0.43
   done
done
