#!/bin/bash
# Small cases: captures on six arms, all-row dense audits, weight hashes, inactive paths, cancellation. Then large matched pairs.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
ARMS="base light dual dual+light together together+light"
export FORCE=1 WEIGHTS=1
cap() { for c in "$@"; do for a in $ARMS; do run $CPU $c capture 0 $a >> $O/capture.jsonl; done; done; }
CPU=0 cap hook trio & CPU=2 cap wedge & wait
for c in hook wedge trio; do OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $c direct 0 base >> $O/direct.jsonl; done
rm -f $O/x-*.npy
for c in sheetbody sheetpec hookp2; do for a in base light dual+light; do run 0 $c time 0 $a >> $O/inactive.jsonl; done; done
unset FORCE
for a in base light dual+light; do run 0 triodense time 0 $a >> $O/inactive.jsonl; done
export FORCE=1
for n in 1 2 3; do for a in light dual+light; do CANCEL=$n run 0 wedge time 0 $a >> $O/cancel.jsonl; done; done
for a in dual+light; do THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 wedge time 0 $a >> $O/threads.jsonl; THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 trio time 0 $a >> $O/threads.jsonl; done
unset FORCE WEIGHTS
# Large: three rotated sets per case. Order rotates so no arm always follows the same neighbour.
big() { c=$1; for r in 1 2 3; do
  case $r in 1) order="base light dual dual+light together together+light";; 2) order="together+light dual+light light together dual base";; 3) order="dual base together+light light dual+light together";; esac
  for a in $order; do run $CPU $c time $r $a >> $O/time.jsonl; done; done; }
CPU=0 big huge & CPU=2 big triobig & wait
for a in base dual dual+light; do run 0 triobig capture 0 $a >> $O/capture.jsonl; done
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 triobig direct 0 base >> $O/direct.jsonl
rm -f $O/x-*.npy
echo done > $O/campaign.done
