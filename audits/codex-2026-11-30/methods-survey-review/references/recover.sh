#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
: "${GRIM_ROOT:?set GRIM_ROOT to 0ebf027}"
for spec in 'notch 3 35 20 0.53 1 --min-length 1.2e-8' 'notch 3 37 20 0.56 1 --min-length 8e-9'; do
    "${PYTHON:-python}" ref.py $spec
done
