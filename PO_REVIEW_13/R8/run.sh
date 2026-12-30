#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" TMPDIR="$work"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for variant in wall reverse; do python -B coupled.py "$work" "$variant";done
python -B check.py generate
python -B check.py
