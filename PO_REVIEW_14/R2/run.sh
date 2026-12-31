#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" MPLBACKEND=Agg TMPDIR="$work"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
python -B cross.py "$work"
python -B freeze.py "$work"
for shape in T F; do python -B trial.py "$work" A "$shape";done
python -B check.py generate
python -B check.py
