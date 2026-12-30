#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash ../../R1/build.sh "$work"
python -B shell.py "$work/enhanced" 32
for n in 40 48; do
    python -B shell.py "$work/enhanced" "$n"
    python -B shell.py "$work/enhanced" "$n" high
done
python -B check.py generate
