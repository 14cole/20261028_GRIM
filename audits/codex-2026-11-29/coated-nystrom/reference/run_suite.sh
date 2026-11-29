#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
checkout=$1
for pair in 'regular32 2' 'asymmetric 4' 'near_gap 4' 'regular32 4' 'asymmetric 8' 'near_gap 8' 'regular32 8' 'asymmetric 16' 'near_gap 16' 'asymmetric 32' 'near_gap 32' 'regular32 16'; do
    set -- $pair
    taskset -c 3 python reference/run_reference.py "$checkout" fixtures reference "$1" "$2"
done
