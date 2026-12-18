#!/bin/bash
# usage: tb.sh LIST OUTDIR   timed chain, one run at a time. each line: TAG THREADS <mf.py arguments; OUT is replaced>
export GHOST_2D_MIRROR_LU=0; OUTDIR=$2; mkdir -p $OUTDIR; cd "$(dirname "$0")"
while read -r tag th rest; do
  [ -z "$tag" ] && continue; [ -s $OUTDIR/$tag.json ] && continue
  OMP_NUM_THREADS=$th OPENBLAS_NUM_THREADS=$th MKL_NUM_THREADS=$th timeout 9000 python mf.py ${rest//OUT/$OUTDIR/$tag.json} threads=$th > $OUTDIR/$tag.log 2>&1
done < $1; echo done > $1.done
