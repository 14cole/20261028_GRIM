#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for spec in 'circle vacuum outer' 'square vacuum core' 'square lossless core' 'square lossy outer'; do
    for r in 1 .98 1.02; do
        nice -n 15 taskset -c "${CPU:-1}" python shipping.py "$1" $spec "$r" --out "${OUT:-shipping}" --sub 48
    done
done
