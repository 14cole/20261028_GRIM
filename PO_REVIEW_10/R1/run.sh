#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_10/R1
for run in "A 5 compact" "A 5 direct" "B 5 direct" "B 5 compact" "A 3 compact" "A 3 direct" "B 3 direct" "B 3 compact";do
    set -- $run
    python -B solver.py "$work" "$1" "$2" 5 12 24 "$3"
done
python -B check.py generate
