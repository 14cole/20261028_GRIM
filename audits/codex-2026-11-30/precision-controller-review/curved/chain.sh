#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
main=$1
research=$2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python sweep.py "$main" "$research" --route research --cpu "${CPU:-1}"
[ ! -e STOP.json ] || exit 1
python sweep.py "$main" "$research" --route research --margin .8 --cpu "${CPU:-1}"
[ ! -e STOP.json ] || exit 1
python sweep.py "$main" "$research" --route stock --cpu "${CPU:-1}"
python score.py
