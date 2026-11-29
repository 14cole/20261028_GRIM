#!/bin/bash
set -eu
repo=${1:?Supply GHOST checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for case_name in wide_sector wide_full; do
  taskset -c "${CPU:-4}" python probe.py "$repo" --case "$case_name" --route modal --repeat 3 --inspect-cutoffs
done
