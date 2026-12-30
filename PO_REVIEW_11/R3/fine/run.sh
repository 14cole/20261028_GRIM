#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
bash ../../../PO_REVIEW_9/R1/build.sh "$work"
python -B fine.py "$work/enhanced" 20 10.05
for f in 10.05 9.95;do python -B fine.py "$work/enhanced" 48 "$f"; done
python -B fine.py "$work/enhanced" 56 10.05
python -B check.py generate
python -B check.py
