#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for spec in 1e-4 1e-3; do
    taskset -c "${CPU:-1}" python ../adaptive/adaptive_run.py inputs/asymmetric.json "runs/candidate-$spec-r2" --target "$spec" --angles 180 --max-unknowns 2304
done
