#!/bin/bash
# MAIN=.. FIRST=.. CAND=.. ./run_memory.sh  -- repeated peak RSS, alternating order, and a virtual-address ceiling scan
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
here=$(cd "$(dirname "$0")" && pwd); mkdir -p results/memory results/ceiling
root() { case $1 in main) echo $MAIN;; first) echo $FIRST;; cand) echo $CAND;; esac; }
for case in bean_dense_rhs_off bean_dense_disk; do
  i=0
  for t in main first cand cand first main main first cand; do
    i=$((i+1)); GRIM_ROOT=$(root $t) python3 "$here/job.py" $t $case results/memory/${case}_${i}_$t | tail -1 | cut -c1-200
  done
done
for cap in $CEILINGS; do
  for t in main first cand cand first main; do
    AS_LIMIT_GIB=$cap GRIM_ROOT=$(root $t) python3 "$here/job.py" $t bean_dense_rhs_off results/ceiling/cap${cap}_${t}_$RANDOM 2>/dev/null | tail -1 | cut -c1-160
  done
done
