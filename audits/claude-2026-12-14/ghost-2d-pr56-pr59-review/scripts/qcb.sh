#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; P=SCRATCH/t/main/tools/GHOST; O=SCRATCH/out
for t in 1e-12 1e-13 1e-14; do python hx.py $P SCRATCH/geo/c_base.geo 1 meters audit $O/cb_tol$t.json step=30 tol=$t > /dev/null 2>&1; done
python hx.py $P SCRATCH/geo/c_base.geo 1 meters audit $O/cb_tiled.json step=30 forcetiled=both > /dev/null 2>&1
for e in contact weighted; do python hx.py $P SCRATCH/geo/c_base.geo 1 meters audit $O/cb_$e.json step=30 exp=$e > /dev/null 2>&1; done
