#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash build.sh "$work"
python -B kernel_check.py "$work" "$work/enhanced" > integrals.txt
python -B audit.py "$work"
python -B audit.py "$work/enhanced" graded
python -B proof.py
python -B proof_check.py
