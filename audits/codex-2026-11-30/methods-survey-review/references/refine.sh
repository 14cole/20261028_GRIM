#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
: "${GRIM_ROOT:?set GRIM_ROOT to 0ebf027}"
for spec in 'notch 3 27 16 0.50 1' 'twin 3 24 13 0.53 1.6' 'notch 3 33 18 0.56 1' 'twin 3 30 15 0.57 2' 'notch 2 45 16 0.5 1' 'twin 2 40 13 0.5 2'; do
    "${PYTHON:-python}" ref.py $spec
done
