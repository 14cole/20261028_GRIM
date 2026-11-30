#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
check() { timeout 100 taskset -c "${CPU:-2}" python solve.py "$checkout" "$1" 3 "$2" --six-limits --ppw "$3"; }
for n in 4 5 7; do check junction 1e-3 "$n"; done
for n in 20 21 22 23 25 26 27; do check junction 1e-4 "$n"; done
for n in 16 17 18 19; do check thin 1e-3 "$n"; done
