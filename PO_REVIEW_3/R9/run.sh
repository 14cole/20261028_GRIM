#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for method in stock align planar both hand signed; do
    python -B solve.py "$method"
done
python -B score.py
python -B tie.py
