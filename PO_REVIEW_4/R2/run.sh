#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
if [[ ${1:-} == --all ]]; then bash reference.sh; fi
for key in one pair four; do
    for f in 3 5; do
        for setting in 8/64/pulse 8/48/pulse/lift/scale 16/48/pulse 8/48 16/48; do
            python coupled.py "$work" "$key/4/$f/$setting"
        done
        if [[ $f == 5 ]]; then python coupled.py "$work" "$key/4/$f/8/48/pulse/fine"; fi
        for setting in 48 32/fine 48/pulse; do
            python coupled.py "$work" "$key/3/$f/6/$setting"
        done
    done
done
for job in one/2/3/4/16 one/3/3/6/48/lift one/4/5/8/48/pulse; do
    python coupled.py "$work" "$job"
done
python score.py
