#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for job in ref/2/3 ref/2/3/dense; do python held.py "$work" "$job"; done
for f in 3 5; do
    for n in 3 4; do
        python held.py "$work" "ref/$n/$f"
        python held.py "$work" "ref/$n/$f/flip"
    done
    python held.py "$work" "mix/4/$f"
done
export GRIM_ROOT="$work/submission" XDG_CACHE_HOME="$work/cache" QT_QPA_PLATFORM=offscreen
(cd ../.. && source PO_REVIEW_5/R3/archive.sh)
for method in po option; do python run_tab.py "$method"; done
python evaluate.py
