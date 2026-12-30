#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for job in '2 3 16' '3 3 32' '4 3 32' '4 5 32'; do python sectors.py "$work" $job; done
python capacity.py "$work"
python evaluate.py
