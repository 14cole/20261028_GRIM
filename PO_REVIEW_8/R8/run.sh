#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_8/R8
python -B geometry.py "$work"
python -B estimate.py
python -B levels.py
python -B check.py
