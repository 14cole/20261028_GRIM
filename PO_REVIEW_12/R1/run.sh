#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$work/mpl" TMPDIR="$work" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
python -B oracle.py "$work/enhanced"
python -B stream.py "$work/enhanced" compact.npz 2 2 2 compact
python -B stream.py "$work/enhanced" replay20.npz 20 10 20
python -B stream.py "$work/enhanced" replay32.npz 32 16 32
python -B check.py generate
python -B check.py
