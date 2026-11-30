#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
b=$1
run(){ timeout -k 2s 90s taskset -c "${CPU:-1}" python case.py "$b" "$@"; }
for size in 16 32 64; do run notch uniform "$size" 3; done
for size in 24 64 128; do run sheet uniform "$size" 3; done
for size in 12 24; do run sheet graded "$size" 3 --layers 2 --ratio .35; run sheet graded "$size" 3 --layers 4 --ratio .18; done
for shape in notch sheet; do
  run "$shape" uniform 6 3 --backend compressed
  run "$shape" graded 6 3 --layers 4 --ratio .18 --backend compressed
done
