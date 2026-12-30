#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
(cd ../.. && source PO_REVIEW_6/archive.sh)
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for key in quad offset; do
    for f in 3 5; do
        for n in 3 4; do
            python direct.py "$work" "$key/$n/$f"
            python mix.py "$work" "$key/$n/$f/1/32/1/control"
        done
        python direct.py "$work" "$key/3/$f/flip"
    done
    for path in po option; do python tab_run.py "$key" 4 "$path"; done
done
python mix.py "$work" quad/2/3/1/16/1/control
python score.py
