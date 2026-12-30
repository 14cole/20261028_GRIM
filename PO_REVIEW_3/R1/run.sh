#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash prepare.sh "$work"
python check.py "$work" almond 3.5/2 3.5/3 5.125/2 5.125/3 7/2 7/3
for shape in four wing; do
    python check.py "$work" "$shape" 1/2 1/3 3/2 3/3
done
python stock.py "$work"
python report.py
