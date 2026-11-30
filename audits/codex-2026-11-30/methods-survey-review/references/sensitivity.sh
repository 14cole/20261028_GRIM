#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
: "${GRIM_ROOT:?set GRIM_ROOT to 0ebf027}"
for spec in 'notch 3 33 20 0.5 1 --min-length 1e-8' 'twin 3 32 17 0.54 2 --min-length 1e-8'; do
    "${PYTHON:-python}" ref.py $spec
done
if ! "${PYTHON:-python}" ref.py notch 3 40 22 0.5 1 --min-length 3e-9; then
    grep -F 'Polynomial near quadrature did not converge' results/notch-p3-h40-d22-r0.5-g1-floor3e-09/error.txt
fi
