#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
python -B ../R1/stream.py "$work/enhanced" order.npz 32 16 56 3 5 8
python -B check.py generate
python -B check.py
