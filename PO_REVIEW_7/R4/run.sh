#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_7/R4
for job in '2 3 24' '4 3 24' '4 5 24' '4 10 40'; do
    python direct_sector.py "$work" $job
    python compress.py "$work" $job
done
python score.py
python check.py
