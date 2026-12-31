#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for tag in center low high;do
    python -Bu ../R4/band18.py "$work" "$tag"
    python -Bu ../R4/shell18.py "$work" "$tag" C
    python -Bu ../R4/coupled.py "$work" "$tag" C
    if [[ $tag == center ]];then python -Bu profile18.py "$work";fi
done
python -B check.py generate
python -B check.py
