#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
: "${GRIM_ROOT:?set GRIM_ROOT to 0ebf027}"
for spec in 'notch 3 9 7 0.50 1' 'twin 3 8 6 0.55 0.45' 'notch 3 14 10 0.50 1' 'twin 3 12 8 0.55 0.75' 'notch 3 20 13 0.50 1' 'twin 3 18 10 0.55 1.10' 'notch 2 24 12 0.53 1' 'twin 2 22 11 0.55 1.40'; do
    "${PYTHON:-python}" ref.py $spec
done
