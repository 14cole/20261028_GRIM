#!/bin/bash
# Weight-cap sensitivity: the candidate with its cap of 512 replaced by 64, 4096 and no cap (scratch copies, one constant changed).
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; W=$S/w
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 FORCE=1
while [ ! -f $O/campaign.done ]; do sleep 20; done
for c in skew400 lobes250 tri3 duo ring400; do i=0
  for a in cap64 cap4096 capoff new; do NEAR=1 taskset -c $i python3 -B $S/s/one.py $W/$([ $a = new ] && echo final/candidate || echo $a) $S/s $c capture 0 $O $a $W/base/native 2>>$O/err.log | tail -1 >> $O/cap.jsonl & i=$((i+1)); done; wait
  OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NEAR= taskset -c 0-3 python3 -B $S/s/one.py $W/tools/GHOST $S/s $c direct 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/cap-direct.jsonl; rm -f $O/x-$c-*.npy
done
echo done > $O/extras.done
