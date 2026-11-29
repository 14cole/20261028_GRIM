#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
checkout=$1
for triple in 'asymmetric 64 1' 'near_gap 64 1' 'regular32 4 2' 'asymmetric 16 2' 'near_gap 16 2' 'regular32 8 2' 'asymmetric 32 2' 'near_gap 32 2' 'asymmetric 128 1' 'near_gap 128 1'; do
    set -- $triple
    taskset -c 3 python reference/run_reference.py "$checkout" fixtures reference "$1" "$2" --order "$3"
done
