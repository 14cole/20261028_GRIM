#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
python -B validate_rows.py "$work"
python -B sphere.py "$work"
for tag in center low high; do
    bash ../R6/operator.sh "$work" "$tag"
    python -B ../R6/current17.py "$work" "$tag"
    python -B ../R6/spectrum.py "$work" "$tag"
    python -B fields17.py "$work" "$tag"
done
(cd ../R6 && python -B check.py generate && python -B check.py)
python -B check.py generate
python -B check.py
