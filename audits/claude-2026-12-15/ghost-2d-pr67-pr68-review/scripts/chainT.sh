#!/bin/bash
cd SCRATCH/s; mkdir -p SCRATCH/out/t SCRATCH/out/u2
G=REPO/audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/geometries/egg_coat.geo
for th in 1 4; do export OMP_NUM_THREADS=$th OPENBLAS_NUM_THREADS=$th MKL_NUM_THREADS=$th GHOST_2D_MIRROR_LU=0
for i in 1 2 3; do for v in standard absorbing; do python c67.py SCRATCH/t/p67/tools/GHOST SCRATCH/out/t/t${th}_${i}__$v.json shape=egg file=$G f=1 variant=$v method=compressed threads=$th > SCRATCH/out/t/t${th}_${i}__$v.log 2>&1; done; done; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in 1 2; do for t in main p68; do python u68.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/u2/u68_${t}_$i.json > SCRATCH/out/u2/u68_${t}_$i.log 2>&1; done; done
echo done > SCRATCH/out/t/alldone
