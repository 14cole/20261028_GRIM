#!/bin/bash
set -eu
cd "$(dirname "$0")"
export MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for spec in 'square vacuum core' 'circle vacuum outer' 'square lossless core' 'square lossy outer'; do
  nice -n 15 taskset -c "${CPU:-1}" python run.py $spec 1 24 --core-sides 192 --rule 24 --weak-order 12 --out "${OUT:-spot}"
done
