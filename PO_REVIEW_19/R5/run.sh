#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for tag in S5 O5 K5;do
    python -Bu ../R4/solve19.py "$work" "$tag"
    if [[ $tag == O5 ]];then python -Bu profile19.py "$work";fi
done
python -B check.py generate
python -B check.py
