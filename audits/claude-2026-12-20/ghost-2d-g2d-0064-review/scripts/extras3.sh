#!/bin/bash
# Follow-ups added after the first results: all-row audits of the memory-pressure fallback and of four-thread runs.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; W=$S/w
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 FORCE=1 NEAR=1
while [ ! -f $O/extras2.done ]; do sleep 20; done
one() { taskset -c $1 python3 -B $S/s/one.py $W/$2 $S/s $3 $4 0 $O $5 $W/base/native 2>>$O/err.log | tail -1 >> $O/$6; }
INJECT=memory one 0 final/candidate skew400 capture newM capture3.jsonl
INJECT=memory one 0 final/candidate lobes250 capture newM capture3.jsonl
for c in skew400 tri3 lobes250; do THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 one 0-3 final/candidate $c capture new4 capture3.jsonl; done
THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 one 0-3 frozen skew400 time old4 threads.jsonl
THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 one 0-3 final/candidate skew400 time new4b threads.jsonl
one 0 frozen skew400 time old1 threads.jsonl
for c in skew400 tri3 lobes250; do OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NEAR= taskset -c 0-3 python3 -B $S/s/one.py $W/tools/GHOST $S/s $c direct 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/direct3.jsonl; rm -f $O/x-$c-*.npy; done
echo done > $O/extras3.done
