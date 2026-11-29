#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root=$1
for line in 'polygon ghost 64 0' 'polygon ny 8 5' 'slot ny 6 11' 'slot ny 10 9'; do
  read -r geo meth n d <<<"$line"
  taskset -c 0 python run.py "$root" "$geo" "$meth" "$n" "$d" "refs/$geo-$meth-$n-$d"
done
