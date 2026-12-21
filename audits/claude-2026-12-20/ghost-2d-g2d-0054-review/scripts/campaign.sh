#!/bin/bash
# Captures, all-row dense audits, thread and fault probes, then alternating timing pairs.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
SMALL="taper apart sweep sheetbody sheetpec taperp2"
export FORCE=1
cap() { for c in "$@"; do for a in base joint dual together; do run $CPU $c capture 0 $a >> $O/capture.jsonl; done; done; }
CPU=0 cap taper sweep sheetpec & CPU=2 cap apart sheetbody taperp2 & wait
for c in $SMALL; do OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $c direct 0 base >> $O/direct.jsonl; done
rm -f $O/x-*.npy
for c in taper apart; do for a in dual together; do for i in 1 2; do THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 KEEP=t4r$i run 0-3 $c time 0 $a >> $O/threads.jsonl; done; done; done
for f in memory:5 interrupt:5 value:5 memory:1; do FAULT=$f run 0 apart time 0 dual >> $O/fault.jsonl; done
tm() { for r in 1 2 3; do for c in "$@"; do
  case $((r % 3)) in 1) order="base together dual";; 2) order="together dual base";; 0) order="dual base together";; esac
  for a in $order; do run $CPU $c time $r $a >> $O/time.jsonl; done; done; done; }
CPU=0 tm taper sweep & CPU=2 tm apart sheetbody & wait
unset FORCE
for a in base dual together; do run 0 bigapart capture 0 $a >> $O/capture.jsonl; done
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 bigapart direct 0 base >> $O/direct.jsonl
rm -f $O/x-*.npy
for r in 1 2; do if [ $r = 1 ]; then order="base together"; else order="together base"; fi
  for a in $order; do run 0 bigapart time $r $a >> $O/time.jsonl; done; done
for a in base together; do run 0 tight time 1 $a >> $O/tight.jsonl; done
echo done > $O/campaign.done
