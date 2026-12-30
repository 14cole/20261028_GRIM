#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for config in 3_40 3_30 4_40 3_50; do
    for f in 3 5; do
        for target in bare one pair four; do
            python -B short.py "$1" "${target}_${config}_${f}"
        done
    done
    if [[ $config == 3_40 ]]; then
        python -B short.py "$1" shifted_3_40_3
    fi
done
