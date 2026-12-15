#!/bin/bash
cd SCRATCH/s
( export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; for t in main p66; do timeout 900 python3 u66b.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/u/u66b_$t.json > SCRATCH/out/u/u66b_$t.log 2>&1; done; touch SCRATCH/out/u/bdone ) &
( printf '%s\n' "main ut_main" "p66 ut_p66" "p65 ut_p65" "comb ut_comb" "main ut_main_on GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1" "comb ut_comb_on GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1" "p66 ut_p66_on GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1" "p65 ut_p65_on GHOST_2D_DIRECT_FLUX=1 GHOST_HMATRIX_PROJECTION_CHECK=1" | xargs -P 2 -L 1 bash SCRATCH/s/ut13.sh; touch SCRATCH/out/ut/alldone ) &
( bash SCRATCH/s/trun.sh SCRATCH/s/lcova.txt 2 SCRATCH/out/cov; bash SCRATCH/s/trun.sh SCRATCH/s/lcovb2.txt 2 SCRATCH/out/cov ) &
wait; touch SCRATCH/out/chain2done
