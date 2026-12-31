#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for case in A B; do
    python -B ../R1/assemble17.py "$work" "$case"
    python -B ../../PO_REVIEW_16/R1/solve.py "$work" "$case.npz" "$case" 12
done
python -B check.py generate
python -B check.py
