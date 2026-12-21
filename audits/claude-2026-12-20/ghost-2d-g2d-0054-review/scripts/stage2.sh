#!/bin/bash
# Large hierarchical sheet: captures, all-row audit, alternating pairs, then shrinking allowances.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
for a in base dual together; do run 0 huge capture 0 $a >> $O/capture.jsonl; done
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 huge direct 0 base >> $O/direct.jsonl
rm -f $O/x-*.npy
for r in 1 2 3; do if [ $r = 2 ]; then order="together base"; else order="base together"; fi
  for a in $order; do run 0 huge time $r $a >> $O/time.jsonl; done; done
for c in huge20 huge14 huge10 huge07; do for a in base together; do run 0 $c time 1 $a >> $O/tight.jsonl; done; done
echo done > $O/stage2.done
