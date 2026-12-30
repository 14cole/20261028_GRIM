#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
for n in 20 32 40; do
    for f in 10 9.95 10.05; do python -B shell.py "$work/enhanced" "$n" "$f"; done
done
for f in 10 9.95 10.05; do python -B shell.py "$work/enhanced" 20 "$f" high; done
bash extra.sh "$work/enhanced"
python -B check.py generate
python -B check.py
