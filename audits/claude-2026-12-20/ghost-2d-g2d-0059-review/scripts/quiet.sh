#!/bin/bash
# Repeat of the small timing quartets with nothing else running: one lane, four rotations, forced and Automatic.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
while [ ! -f $O/extras.done ]; do sleep 20; done
for r in 1 2 3 4; do for c in gap2 fins mix dense17 backed2 jitter2k; do
  case $((r%4)) in 1) order="base radial stream joint";; 2) order="joint stream radial base";; 3) order="stream base joint radial";; 0) order="radial joint base stream";; esac
  for a in $order; do FORCE=1 run 1 $c time $r $a >> $O/quiet-forced.jsonl; done
  for a in $order; do run 1 $c time $r $a >> $O/quiet-auto.jsonl; done; done; done
echo done > $O/quiet.done
