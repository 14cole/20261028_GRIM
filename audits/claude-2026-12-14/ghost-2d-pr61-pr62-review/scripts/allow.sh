#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd SCRATCH/s
G=SCRATCH/t/p62/tools/GHOST
python tallow.py $G SCRATCH/geo/rotated80.geo 1.46 SCRATCH/out/allow/rot_p2.json degree=2 ppw=60 fault=1e-6 > SCRATCH/out/allow/rot_p2.log 2>&1
python tallow.py $G SCRATCH/geo/new/w_type2_pec.geo 10 SCRATCH/out/allow/pec.json ppw=200 fault=1e-6 > SCRATCH/out/allow/pec.log 2>&1
python tallow.py $G SCRATCH/geo/new/w_type1_dielectric_bridge.geo 10 SCRATCH/out/allow/sheet.json ppw=60 fault=1e-6 > SCRATCH/out/allow/sheet.log 2>&1
python tallow.py $G SCRATCH/geo/rotated80.geo 2.9 SCRATCH/out/allow/rot_2p9.json fault=1e-9 > SCRATCH/out/allow/rot_2p9.log 2>&1
python tallow.py $G SCRATCH/geo/rotated80.geo 1.46 SCRATCH/out/allow/rot_f3.json fault=1e-3 > SCRATCH/out/allow/rot_f3.log 2>&1
echo done > SCRATCH/out/allow/done
