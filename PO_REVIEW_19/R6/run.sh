#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLCONFIGDIR="$temp/mpl" XDG_CACHE_HOME="$temp/cache" PYTHONDONTWRITEBYTECODE=1
python -B check.py generate
python -B check.py
