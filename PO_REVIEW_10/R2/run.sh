#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_10/R2
python -B trial.py "$work" 9 mesh
python -B trial.py "$work" 18 mesh
python -B facets.py
python -B check.py mesh
for k in 0 1; do python -B trial.py "$work" 18 "$k"; done
python -B compare.py
python -B check.py
