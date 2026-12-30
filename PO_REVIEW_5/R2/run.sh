#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export MPLCONFIGDIR="$work/mpl"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
if [[ ${1:-} == --all ]]; then bash ../R1/run.sh; fi
for f in 3 5; do
    for key in one pair four; do
        for n in 3 4; do python band.py "$work" "$key/$n/$f/1/32/1"; done
        python band.py "$work" "$key/4/$f/1/16/1/control"
    done
    for offset in 0 2; do python band.py "$work" "one/3/$f/$offset/32/1/control"; done
done
for job in one/2/3/1/32/1 one/2/3/1/24/1/control one/2/3/1/24/1/bare one/3/3/1/32/1/fine one/3/3/1/32/2/control; do
    python band.py "$work" "$job"
done
for job in one/4/5/0/32/1/control one/4/5/1/32/2/control; do python band.py "$work" "$job"; done
for key in pair four; do
    for f in 3 5; do python band.py "$work" "$key/3/$f/0/32/1/control"; done
done
python audit.py "$work"
python score_band.py
