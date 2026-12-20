#!/bin/bash
# usage: strun2.sh OUTDIR SEED CASE...  as strun.sh but with the validation-row stream fixed (st2.py)
R=$(cd "$(dirname "$0")/.." && pwd); O=$1; SEED=$2; shift 2; mkdir -p $O
for c in "$@"; do for tr in c01 c02; do f=$O/$(echo $c | tr ':' '_')-s$SEED-$tr.json; [ -f $f ] && continue
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 timeout 3000 python3 $R/s/st2.py $R/t/$tr $c $f $SEED > ${f%.json}.log 2>&1; done; done
touch $O/done-$SEED
