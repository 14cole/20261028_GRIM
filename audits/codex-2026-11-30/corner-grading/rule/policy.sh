#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for a in 35 85 135; do
 for p in 2 3 1; do
   targets='1e-3 1e-4'
   if [[ $p == 1 ]]; then targets='1e-3'; fi
   for t in $targets; do
    timeout 35s taskset -c "${CPU:-4}" python study.py "$1" "$a" "$p" pred"$t" --selection predict --ratio .5 --target "$t" || echo "limited trial $a $p $t"
   done
 done
done
