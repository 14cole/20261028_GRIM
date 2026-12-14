#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd SCRATCH/t/main/tools/GHOST && python -m unittest discover -s tests > SCRATCH/out/ut_main.log 2>&1; echo "main $?" >> SCRATCH/out/ut_done.txt
cd SCRATCH/t/p60/tools/GHOST && GHOST_HMATRIX_PROJECTION_CHECK=0 python -m unittest discover -s tests > SCRATCH/out/ut_p60_off.log 2>&1; echo "off $?" >> SCRATCH/out/ut_done.txt
cd SCRATCH/t/p60/tools/GHOST && GHOST_HMATRIX_PROJECTION_CHECK=1 python -m unittest discover -s tests > SCRATCH/out/ut_p60_on.log 2>&1; echo "on $?" >> SCRATCH/out/ut_done.txt
