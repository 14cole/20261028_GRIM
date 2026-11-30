#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for s in 'square vacuum core' 'circle vacuum outer' 'square lossless core' 'square lossy outer'; do
    for ratio in 1 0.98 1.02; do
        for n in 8 16; do
            nice -n 15 taskset -c "${CPU:-0}" python run.py $s "$ratio" "$n" --out "${OUT:-results}"
        done
    done
done
