#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 XDG_CACHE_HOME="$work/cache" MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
for tag in order graded; do
    for case in full swept; do
        python -B solve.py "$work/enhanced" "$case" "$tag"
    done
done
python -B check.py generate
