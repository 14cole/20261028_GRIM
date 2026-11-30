#!/usr/bin/env bash
set -eu
root=$1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for t in 1 2 3; do
 if [[ $t == 2 ]]; then order='grad equal'; else order='equal grad'; fi
 for j in $order; do
  if [[ $j == equal ]]; then o=equal; else o=all; fi
  for p in 1 2 3; do
   taskset -c "${CPU:-4}" python study.py "$root" 35 "$p" "pair${j}${t}" --ratio .45 --layers 2 --selection "$o"
  done
 done
done
