#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for mode in one eight corners1 corners8 all8 ref1 ref2 bend8 bendref; do
    taskset -c "${CPU:-4}" python trial.py "$1" "$mode" results
done
for mode in all8 corners8 eight; do
    taskset -c "${CPU:-4}" python trial.py "$1" "$mode" results --rep 2
done
