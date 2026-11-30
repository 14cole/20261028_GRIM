#!/usr/bin/env bash
# Reference ladder and auxiliary controls used alongside run.sh
set -eu
cd "$(dirname "$0")"
export GRIM_ROOT="${GRIM_ROOT:-$PWD/../baseline}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="${PYTHON:-python}"
for spec in '0.06 10 9' '0.06 18 12' '0.06 28 13' '0.06 34 12 --degree 2'; do "$PY" ghost_slot.py $spec; done
for spec in '0.3 8 8 32 stock --radius 3' '0.06 8 8 48 stock --radius 3' '0.06 8 8 32 align' '0.06 6 6 32 stock' '0.06 10 10 32 stock' '0.06 6 6 32 align' '0.3 8 8 32 stock'; do "$PY" slot_case.py $spec; done
for spec in '0.3 stock' '0.3 align' '0.06 stock' '0.06 align'; do "$PY" trace_check.py $spec; done
"$PY" score.py
