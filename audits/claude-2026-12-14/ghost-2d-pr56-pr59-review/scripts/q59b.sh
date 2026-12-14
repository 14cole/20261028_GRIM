#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; O=SCRATCH/out; g=SCRATCH/geo/sc2800.geo
for T in main p59; do
python hx.py SCRATCH/t/$T/tools/GHOST $g 32 meters auto $O/r59_big_reject_$T.json profile=1 keepmesh=1 step=30 sheetfault=reject save=$O/r59_big_reject_$T.npz > /dev/null 2>&1
done
python hx.py SCRATCH/t/p59/tools/GHOST $g 32 meters auto $O/r59_big_ok_p59.json profile=1 keepmesh=1 step=30 save=$O/r59_big_ok_p59.npz > /dev/null 2>&1
