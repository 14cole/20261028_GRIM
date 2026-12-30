#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash R1/build.sh "$work"
python -B extra.py "$work/enhanced" 5 fine 20 96 3 5 8
python -B extra.py "$work/enhanced" 5 az 20 192 2 4 6
python -B finer.py 5
