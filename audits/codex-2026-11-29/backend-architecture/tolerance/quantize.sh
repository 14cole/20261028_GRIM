#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root=$1
for config in 'polygon ghost 10 2' 'polygon ny 13 2' 'polygon ny 13 3' 'polygon ghost 10 3' 'slot ghost 33 1' 'slot ghost 36 1' 'slot ghost 48 1' 'slot ghost 96 1' 'slot ghost 112 1'; do
  read -r geo meth n rep <<<"$config"
  taskset -c 0 python run.py "$root" "$geo" "$meth" "$n" 0 "quant/$geo-$meth-$n-$rep"
done
for config in 'polygon ghost 3 1' 'slot ghost 34 1' 'slot ghost 35 1' 'slot ghost 120 1'; do
 read -r geo meth n rep <<<"$config"
 taskset -c 0 python run.py "$root" "$geo" "$meth" "$n" 0 "quant/$geo-$meth-$n-$rep"
done
for rep in 2 3; do
 for config in 'polygon 3' 'slot 36' 'slot 120'; do
  read -r geo n <<<"$config"
  taskset -c 0 python run.py "$root" "$geo" ghost "$n" 0 "quant/$geo-ghost-$n-$rep"
 done
done
