#!/bin/bash
cd SCRATCH/s
bash trun.sh laud16.txt 1 SCRATCH/out/aud aud63.py
mkdir -p SCRATCH/out/slab
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for t in main p67 p68 comb; do (cd SCRATCH/t/$t/tools/GHOST && python scripts/benchmark_twod_asymmetric.py slabs4 audit > SCRATCH/out/slab/slabs4_audit__$t.json 2> SCRATCH/out/slab/slabs4_audit__$t.log); done
(cd SCRATCH/t/comb/tools/GHOST && GHOST_2D_COATING_POTENTIAL=absorbing python scripts/benchmark_twod_asymmetric.py slabs4 audit > SCRATCH/out/slab/slabs4_audit__comb_abs.json 2> SCRATCH/out/slab/slabs4_audit__comb_abs.log)
echo done > SCRATCH/out/slab/alldone
