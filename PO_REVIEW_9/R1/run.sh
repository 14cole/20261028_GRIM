#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl"
bash audit.sh
bash build.sh "$work"
python -B whole.py "$work" a full 10 96 3 2 4 6
for f in 3 5; do
    python -B whole.py "$work" b full 15 96 "$f" 2 4 6
    python -B whole.py "$work" c full 20 96 "$f" 2 4 6
    python -B whole.py "$work" z full 15 192 "$f" 2 4 6
    python -B whole.py "$work" q full 15 96 "$f" 3 5 8
    python -B whole.py "$work/enhanced" e full 15 96 "$f" 2 4 6
    python -B whole.py "$work/enhanced" d full 24 96 "$f" 2 4 6
done
python -B ../assess.py full
python -B check.py
