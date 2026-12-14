#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; P=SCRATCH/t/main/tools/GHOST; O=SCRATCH/out
for t in 1e-12 1e-14; do python hx.py $P SCRATCH/geo/c_base.geo 1 meters audit $O/cb_extra_tol$t.json step=30 tol=$t sheetfault=extra extra=2 > /dev/null 2>&1; done
./q56d.sh
