#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for key in one pair four; do
    for f in 3 5; do
        for n in 2 3 4; do
            python direct.py "$work" "$key/$n/$f"
            if (( n > 2 )); then python direct.py "$work" "$key/$n/$f/flip"; fi
        done
    done
done
for job in one/2/3/other one/2/3/fine one/5/5; do python direct.py "$work" "$job"; done
python reference.py
