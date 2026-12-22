#!/bin/bash
# Physical reference: finer meshes of the two smooth bodies on the candidate and on stock dense, compared later by phys.py.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; W=$S/w
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 FORCE=1 KEEP=1
while [ ! -f $O/extras.done ]; do sleep 20; done
i=0; for c in skew400fine lobes250fine; do NEAR=1 taskset -c $i python3 -B $S/s/one.py $W/final/candidate $S/s $c time 0 $O new $W/base/native 2>>$O/err.log | tail -1 >> $O/fine.jsonl & i=$((i+1)); done; wait
echo done > $O/extras2.done
