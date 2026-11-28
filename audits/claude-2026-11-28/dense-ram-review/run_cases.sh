#!/bin/bash
# MAIN=<f6e43cf> FIRST=<b889ef6> CAND=<fd73eb9> ./run_cases.sh   -- every case once per tree, fresh processes
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
here=$(cd "$(dirname "$0")" && pwd); mkdir -p results/cases
for case in bean_dense_memory bean_dense_disk bean_dense_tail bean_dense_batch7 bean_dense_rhs_on bean_dense_rhs_off bean_dense_p2 bean_dense_p3 \
            bean_compressed_h bean_compressed_tile bean_automatic bean_bistatic bean_two_frequencies bean_pec_dense bean_pec_compressed coated_dense coated_compressed; do
  for t in main first cand; do
    root=$MAIN; [ $t = first ] && root=$FIRST; [ $t = cand ] && root=$CAND
    GRIM_ROOT=$root python3 "$here/job.py" $t $case results/cases/${case}_$t | tail -1 | cut -c1-260
  done
done
