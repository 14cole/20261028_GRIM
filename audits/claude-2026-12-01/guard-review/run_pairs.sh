#!/bin/bash
# STOCK, PATCHED, ALLPAIR = three source trees (main 394f782; with Codex's patch; patch with the selector forced on)
R=results; F=$R/fixtures.npz
[ -f $R/ref.npz ] || { for j in 0 1 2 3; do python pairs.py ref $F $R/ref_$j.npz $((j*250)) $((j*250+250)) > $R/ref_$j.log 2>&1 & done; wait
  python -c "
import numpy as np
z=[np.load('$R/ref_%d.npz'%j) for j in range(4)]; ref=z[0]['ref'].copy(); sp=z[0]['spread'].copy()
for j,a in enumerate(z): ref[j*250:j*250+250]=a['ref'][j*250:j*250+250]; sp[j*250:j*250+250]=a['spread'][j*250:j*250+250]
np.savez('$R/ref.npz',ref=ref,spread=sp)"; rm $R/ref_?.npz; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# native kernels on every pair; NumPy kernels on every third pair; four workers; batches of the pairs that returned singly
for kern in native numpy; do for v in allpair patched stock; do
  root=$STOCK; [ $v = patched ] && root=$PATCHED; [ $v = allpair ] && root=$ALLPAIR; every=1; [ $kern = numpy ] && every=3; o=$R/${v}_${kern}
  [ -f ${o}_single.npz ] || { for j in 0 1 2 3; do GRIM_ROOT=$root python pairs.py run $F ${o}_single.p$j.npz $kern single $j 4 $every > ${o}_single.p$j.log 2>&1 & done; wait
    python pairs.py merge ${o}_single.npz ${o}_single.p?.npz && cat ${o}_single.p?.log > ${o}_single.log && rm ${o}_single.p?.*; }
  [ -f ${o}_batch.npz ] || GRIM_ROOT=$root python pairs.py run $F ${o}_batch.npz $kern batch > ${o}_batch.log 2>&1
done; done
