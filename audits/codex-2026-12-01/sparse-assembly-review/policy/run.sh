#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NESTED_G_ANC=256 NESTED_DELTA=.05
while [ "$#" -ge 3 ]; do
    "${PYTHON:-python}" probe.py "$1" "$2" "$3" > "results/$2$3_$1.log" 2>&1
    shift 3
done
