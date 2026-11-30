#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for p in 2 3; do for t in 1e-3 1e-4; do
 taskset -c "${CPU:-4}" python study.py "$1" 85 "$p" "pred$t" --selection predict --ratio .5 --target "$t" --freq 15
done; done
