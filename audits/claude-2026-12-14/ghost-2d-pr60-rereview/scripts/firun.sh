#!/bin/bash
# usage: firun.sh LIST PARALLEL
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; one() { tag=$1; shift; [ -s SCRATCH/out/fi/$tag.json ] || timeout 1500 python hx.py "$@" > /dev/null 2>&1; }; export -f one
xargs -P $2 -L 1 bash -c 'one "$@"' _ < $1; echo done > $1.done
