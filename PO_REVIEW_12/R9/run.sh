#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
for orders in 346 258 256 248; do
    python -B quadrature.py "$work/enhanced" "$orders"
done
python -B verify.py generate
python -B verify.py
