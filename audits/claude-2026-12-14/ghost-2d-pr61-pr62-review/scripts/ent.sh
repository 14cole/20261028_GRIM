#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd SCRATCH/s
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/ell40_o20.json ellipses n=40 k=2 pairs=8 order=20 digits=40 > SCRATCH/out/ent/ell40_o20.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/dist120.json distorted n=120 k=2 gap=.6 pairs=40 order=14 digits=30 > SCRATCH/out/ent/dist120.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/quads160.json quads n=160 k=1.5 gap=.5 pairs=40 order=14 digits=30 > SCRATCH/out/ent/quads160.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/mixed100_lossy.json mixed_orient n=100 k=2-0.3j gap=.5 pairs=40 order=14 digits=30 > SCRATCH/out/ent/mixed100_lossy.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/nested60.json nested n=60 k=1 pairs=40 order=14 digits=30 > SCRATCH/out/ent/nested60.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/three80_atten.json three n=80 k=3-1.5j gap=.5 pairs=40 order=14 digits=30 > SCRATCH/out/ent/three80_atten.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/dist400_far.json distorted n=400 k=0.5 gap=2 pairs=40 order=14 digits=30 > SCRATCH/out/ent/dist400_far.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/quads800.json quads n=800 k=4 gap=.3 pairs=40 order=14 digits=30 > SCRATCH/out/ent/quads800.log 2>&1
python fx_entries.py SCRATCH/t/p61/tools/GHOST SCRATCH/out/ent/dist120_hik.json distorted n=120 k=8 gap=.6 pairs=10 order=14 digits=30 > SCRATCH/out/ent/dist120_hik.log 2>&1
echo done > SCRATCH/out/ent/done
