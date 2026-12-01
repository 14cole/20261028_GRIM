#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python generate.py "$REBUTTAL"
python run.py auto fem8 fem12 reference
python variants.py
python native.py star_ppw19 standard
python score.py
python score_variants.py
