#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
unset GRIM_ROOT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
git -C ../.. diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- GRIM_Backend tools/GHOST
git -C ../.. apply --check PO_REVIEW_4/R1/cutoff.patch
mkdir -p evidence
python -B bracket.py
for mode in stock round3 candidate; do
    python -B fields.py "$mode"
done
python -B shadow.py
python -B timing.py
python -B strict.py
python -B score.py
