#!/bin/bash
# MAIN=<export of 38ce928> CAND=<export of e658513> ./run_pairs.sh <outdir> <backend> [panels_per_side]
# Fresh process per solve; order main, candidate, candidate, main, repeated twice.
out=$1; backend=$2; n=${3:-3}; mkdir -p $out; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
here=$(cd "$(dirname "$0")" && pwd)
i=0
for t in main cand cand main main cand cand main; do
  i=$((i+1)); root=$MAIN; [ $t = cand ] && root=$CAND
  GRIM_ROOT=$root python3 "$here/job.py" $t $backend $out/${backend}_${i}_$t $n | tail -1 | cut -c1-330
done
