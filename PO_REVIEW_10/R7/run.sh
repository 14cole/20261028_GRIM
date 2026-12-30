#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
python -B solve.py "$work/enhanced" 15
python -B solve.py "$work/enhanced" 20
python -B check.py generate
python -B check.py
