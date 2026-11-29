#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST source checkout}
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for sub in 48 72; do
    taskset -c "${CPU:-3}" python ../reference/run_reference.py "$checkout" inputs runs asymmetric "$sub" --order 3
done
