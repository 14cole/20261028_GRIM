#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export GRIM_ROOT="${GRIM_ROOT:-$PWD/../baseline}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="${PYTHON:-python}"
for row in '0.3 8 8 64 stock' '0.3 8 8 32 aligngrade' '0.3 8 8 32 split2' '0.3 8 8 32 align' '0.3 8 8 16 stock' '0.06 8 8 32 stock' '0.06 8 8 64 stock' '0.06 8 8 32 aligngrade' '0.06 8 12 32 stock' '0.3 8 8 32 offgrade' '0.3 8 8 32 split4' '0.06 8 12 32 aligngrade' '0.3 8 12 32 aligngrade' '0.3 8 8 32 stock --plain' '0.06 10 12 48 aligngrade'; do
    "$PY" slot_case.py $row
done
