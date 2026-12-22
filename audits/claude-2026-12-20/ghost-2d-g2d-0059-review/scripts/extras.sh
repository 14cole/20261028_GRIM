#!/bin/bash
# After the main campaign: true fit-seed variation on the two adverse two-body cases, and the cost of rejected batches.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 FORCE=1
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
while [ ! -f $O/campaign.done ]; do sleep 20; done
for c in pebbles gap2; do for r in 3 4 5 6; do i=0; for a in base radial stream joint; do FITSEED=1 run $i $c capture $r $a >> $O/seed.jsonl & i=$((i+1)); done; wait; done
  OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $c direct 0 base >> $O/seed-direct.jsonl; rm -f $O/x-$c-*.npy; done
for r in 1 2 3; do case $r in 1) order="base radial stream joint";; 2) order="joint stream radial base";; 3) order="stream base joint radial";; esac
  for a in $order; do run 0 coarsebig time $r $a >> $O/time-fallback.jsonl; done; done
echo done > $O/extras.done
