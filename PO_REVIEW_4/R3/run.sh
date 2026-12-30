#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
python -B solve.py "$work"
python -B po.py
python -B timing.py
python -B score.py
