#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for job in one/2/3 one/2/3/fine pair/2/3 pair/2/3/dense four/2/3 four/2/3/dense; do
    python -B solve.py "$work" "$job"
done
for key in one pair four; do
    for f in 3 5; do
        for n in 3 4; do
            for opt in '' '/flip'; do
                python -B solve.py "$work" "$key/$n/$f$opt"
            done
        done
    done
done
python -B score.py
