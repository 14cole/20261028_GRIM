#!/bin/bash
# STOCK, PATCHED, ALLPAIR = three source trees (main 394f782; with Codex's patch; patch with the selector forced on)
R=results; F=$R/fixtures.npz
[ -f $R/ref.npz ] || { for j in 0 1 2 3; do python pairs.py ref $F $R/ref_$j.npz $((j*250)) $((j*250+250)) > $R/ref_$j.log 2>&1 & done; wait
  python -c "
import numpy as np
z=[np.load('$R/ref_%d.npz'%j) for j in range(4)]; ref=z[0]['ref'].copy(); sp=z[0]['spread'].copy()
for j,a in enumerate(z): ref[j*250:j*250+250]=a['ref'][j*250:j*250+250]; sp[j*250:j*250+250]=a['spread'][j*250:j*250+250]
np.savez('$R/ref.npz',ref=ref,spread=sp)"; rm $R/ref_?.npz; }
one() { v=$1; root=$STOCK; [ $v = patched ] && root=$PATCHED; [ $v = allpair ] && root=$ALLPAIR
  for kern in native numpy; do for mode in single batch; do
    [ -f $R/${v}_${kern}_$mode.npz ] || GRIM_ROOT=$root OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python pairs.py run $F $R/${v}_${kern}_$mode.npz $kern $mode
  done; done; }
for v in stock patched allpair; do one $v > $R/run_$v.log 2>&1 & done; wait
