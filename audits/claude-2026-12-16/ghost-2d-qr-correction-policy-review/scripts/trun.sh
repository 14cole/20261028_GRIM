#!/bin/bash
# usage: trun.sh LIST PARALLEL OUTDIR [SCRIPT]   each line: TAG <arguments; the token OUT is replaced by OUTDIR/TAG.json>
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
export OUTDIR=$3 SCRIPT=${4:-tx.py}; mkdir -p $OUTDIR
cd "$(dirname "$0")"
one() { tag=$1; shift; args=("${@/#OUT/$OUTDIR/$tag.json}"); [ -s $OUTDIR/$tag.json ] || timeout 3000 python $SCRIPT "${args[@]}" > $OUTDIR/$tag.log 2>&1; }; export -f one
xargs -P $2 -L 1 bash -c 'one "$@"' _ < $1; echo done > $1.done
