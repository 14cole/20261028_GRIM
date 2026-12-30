#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python exact.py
python wedges.py
for method in stock angle angle stock; do python angle.py "$method"; done
python spheres.py
python score.py
