#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for a in 35 85 135; do
 for ratio in .25 .45; do
  taskset -c "${CPU:-4}" python study.py "$1" "$a" 1 "patched${ratio#.}" --ratio "$ratio" --layers 2
 done
done
