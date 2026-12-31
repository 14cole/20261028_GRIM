#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash build.sh "$work"
python -Bu compact19.py "$work"
for grid in a b; do
    for tag in D5 D3 D7 S5 O5 K5; do
        python -Bu reference19.py "$work" "${tag}${grid}"
    done
done
python -Bu check.py generate
python -Bu check.py
