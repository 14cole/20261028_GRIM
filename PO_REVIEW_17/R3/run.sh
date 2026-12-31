#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash execute.sh "$work"
python -Bu solve17.py "$work" build mid
python -Bu solve17.py "$work" solve mid
python -B check.py generate
python -B check.py
