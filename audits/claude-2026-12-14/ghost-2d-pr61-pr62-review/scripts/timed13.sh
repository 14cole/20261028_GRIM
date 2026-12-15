#!/bin/bash
cd SCRATCH/s
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python crcbench.py SCRATCH/t/p62/tools/GHOST SCRATCH/geo/rotated80.geo 1.46 SCRATCH/out/crc/rot.json > SCRATCH/out/crc/rot.log 2>&1
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python crcbench.py SCRATCH/t/p62/tools/GHOST SCRATCH/geo/bodies600.geo 1 SCRATCH/out/crc/bod.json > SCRATCH/out/crc/bod.log 2>&1
# trun.sh pins BLAS threads to 1 through the environment; tx.py's own threads= option drives the solver scope
./trun.sh tm.txt 1 SCRATCH/out/tm
echo done > SCRATCH/out/tm/done
