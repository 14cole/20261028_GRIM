#!/bin/bash
R=SCRATCH
cd $R/s
CFGS="disk sep mem main p54" CFGS2="main mem p54 sep disk" ./t8.sh T 2 3850
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 python hx.py $R/t/p55/tools/GHOST $R/geo/sc3850.geo 44.000000 meters compressed $R/out/A_sc3850_disk.json threads=1 pair=disk rsstrace=1 > /dev/null 2>&1
CFGS="disk sep mem main" CFGS2="main mem sep disk" ./t8.sh T 2 7700
