#!/bin/bash
cd SCRATCH/s; mkdir -p SCRATCH/out/u
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for t in main p65 comb; do python3 u65.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/u/u65_$t.json > SCRATCH/out/u/u65_$t.log 2>&1; done
for t in main p66 comb main p66; do n=$t; [ -f SCRATCH/out/u/u66_$t.json ] && n=${t}_2; python3 u66.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/u/u66_$n.json > SCRATCH/out/u/u66_$n.log 2>&1; done
touch SCRATCH/out/u/done
