#!/usr/bin/env bash
set -euo pipefail
kernels=$(cd "${1:?supply the kernel build directory from R3/run.sh}" && pwd)
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B algebra.py
for f in 3 5; do
    for n in 3 4; do python -B controls.py "$kernels" "$n" "$f"; done
done
python -B score.py
python -B check.py
