#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/matplotlib"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
python -B bor.py
python -B refine.py
python -B coupling.py
python -B triangles.py "$work"
python -B null.py "$work"
python -B timed.py
python -B score.py
