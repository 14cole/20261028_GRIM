#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_9/R2
python -B geometry.py "$work"
python -B figure.py
for job in '2 std' '3 std' '2 reverse' '3 reverse'; do
    python -B run.py "$work" $job
done
python -B score.py
python -B pattern.py
python -B check.py
