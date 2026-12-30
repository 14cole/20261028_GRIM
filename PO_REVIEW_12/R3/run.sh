#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
for n in 40 48 56 32;do python -B control.py "$work/enhanced" "$n" frozen;done
for n in 48 56;do python -B control.py "$work/enhanced" "$n" uniform;done
for key in aft cylinder ogive;do python -B control.py "$work/enhanced" 56 "$key";done
python -B check.py generate
python -B check.py
