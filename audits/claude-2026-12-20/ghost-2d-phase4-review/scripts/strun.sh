#!/bin/bash
# usage: strun.sh OUTDIR CASE...   runs each case on c01 then c02, skipping finished ones
R=$(cd "$(dirname "$0")/.." && pwd); O=$1; shift; mkdir -p $O
for c in "$@"; do for tr in c01 c02; do f=$O/$(echo $c | tr ':' '_')-$tr.json; [ -f $f ] && continue
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 timeout 3000 python3 $R/s/st.py $R/t/$tr $c $f > ${f%.json}.log 2>&1; done; done
touch $O/done
