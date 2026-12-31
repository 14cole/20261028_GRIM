#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
fixed="$work/fixed"
bash ../../PO_REVIEW_3/R1/prepare.sh "$fixed"
python -B ../R1/assemble.py "$fixed" original
python -B finer.py "$work"
python -B project.py "$work"
python -B samples.py "$work"
python -B diagonal.py "$work" build
python -B edges.py "$work"
python -B replay.py "$fixed" "$work"
python -B diagonal.py "$fixed" original
python -B diagonal.py "$work" solve
python -B diagonal.py "$work" edge
python -B check.py generate
python -B check.py
