#!/bin/bash
# MAIN, PR11 = exports of 394f782 and 31b5c37.  Reference for the new set, then the candidate on both sets, then main on the new set.
R=results; G=../guard-review; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
[ -f $R/ref2.npz ] || { for j in 0 1 2 3; do python $G/pairs.py ref $R/fixtures2.npz $R/ref2_$j.npz $((j*190)) $((j*190+190)) > $R/ref2_$j.log 2>&1 & done; wait
  python -c "
import numpy as np
z=[np.load('$R/ref2_%d.npz'%j) for j in range(4)]; ref=z[0]['ref'].copy(); sp=z[0]['spread'].copy()
for j,a in enumerate(z): ref[j*190:j*190+190]=a['ref'][j*190:j*190+190]; sp[j*190:j*190+190]=a['spread'][j*190:j*190+190]
np.savez('$R/ref2.npz',ref=ref,spread=sp)"; rm $R/ref2_?.npz; }
one() { tree=$1; fx=$2; o=$3; kern=$4; every=$5
  [ -f ${o}_single.npz ] || { for j in 0 1 2 3; do GRIM_ROOT=$tree python $G/pairs.py run $fx ${o}_single.p$j.npz $kern single $j 4 $every > ${o}_single.p$j.log 2>&1 & done; wait
    python $G/pairs.py merge ${o}_single.npz ${o}_single.p?.npz && cat ${o}_single.p?.log > ${o}_single.log && rm ${o}_single.p?.*; }
  [ -f ${o}_batch.npz ] || GRIM_ROOT=$tree python $G/pairs.py run $fx ${o}_batch.npz $kern batch > ${o}_batch.log 2>&1; }
one $PR11 $R/fixtures2.npz $R/new_pr11_native native 1
one $PR11 $G/results/fixtures.npz $R/old_pr11_native native 1
one $PR11 $R/fixtures2.npz $R/new_pr11_numpy numpy 1
one $PR11 $G/results/fixtures.npz $R/old_pr11_numpy numpy 3
one $MAIN $R/fixtures2.npz $R/new_main_native native 1
