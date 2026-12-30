#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for f in 3 5; do
    for n in 3 4 5; do
        for flag in '' '/flip'; do python irregular.py "$work" "direct/$n/$f$flag"; done
    done
    python irregular.py "$work" "hybrid/5/$f"
    for key in hybrid check; do python irregular.py "$work" "$key/4/$f"; done
done
python evaluate.py
