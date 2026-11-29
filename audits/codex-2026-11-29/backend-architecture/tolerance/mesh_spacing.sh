#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for params in 'ny 10' 'ny 12' 'ny 13' 'ny 14' 'ny 16' 'ghost 9' 'ghost 10' 'ghost 12'; do
  read -r method n <<<"$params"
  taskset -c 0 python run.py "$1" polygon "$method" "$n" 0 "spacing/$method-$n"
done
