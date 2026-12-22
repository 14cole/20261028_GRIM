#!/bin/bash
# Two 10,000-unknown high-contrast audits, added after skew400big was refused by the condition limit.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; W=$S/w
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 FORCE=1
while [ ! -f $O/extras3.done ]; do sleep 20; done
for c in lossybig ringbig; do
  NEAR= taskset -c 0 python3 -B $S/s/one.py $W/tools/GHOST $S/s $c capture 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/big.jsonl &
  NEAR=1 taskset -c 1 python3 -B $S/s/one.py $W/frozen $S/s $c capture 0 $O old $W/base/native 2>>$O/err.log | tail -1 >> $O/big.jsonl &
  NEAR=1 taskset -c 2 python3 -B $S/s/one.py $W/final/candidate $S/s $c capture 0 $O new $W/base/native 2>>$O/err.log | tail -1 >> $O/big.jsonl &
  wait
  OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NEAR= taskset -c 0-3 python3 -B $S/s/one.py $W/tools/GHOST $S/s $c direct 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/big-direct.jsonl; rm -f $O/x-$c-*.npy
done
echo done > $O/extras4.done
