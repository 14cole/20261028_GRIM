#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?export GRIM_ROOT as main at 394f782}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for setting in '3 4 6 .5' '3 7 9 .5' '3 10 12 .5' '3 14 13 .55' '2 14 13 .55'; do
    "${PYTHON:-python}" reference.py "$GRIM_ROOT" $setting
done
