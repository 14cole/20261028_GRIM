#!/bin/bash
cd SCRATCH/s
until [ -f lq4.txt.done ]; do sleep 20; done
bash trun.sh lq5.txt 3 SCRATCH/out/q5 rq.py
printf 'egg_p3_std REPO/tools/GHOST SCRATCH/geo/egg_coat.geo 0.5 meters OUT rhs=auto degree=3\negg_p3_wtd REPO/tools/GHOST SCRATCH/geo/egg_coat.geo 0.5 meters OUT rhs=auto degree=3 env=GHOST_HMATRIX_EXPERIMENT:weighted\n' > lq6.txt
bash trun.sh lq6.txt 1 SCRATCH/out/q6 rq.py
for rep in 1 2 3; do for v in std wtd tight wtd std tight; do case $v in std) e="";; wtd) e="env=GHOST_HMATRIX_EXPERIMENT:weighted";; tight) e="env=GHOST_HMATRIX_COATING_ACCURACY:tight";; esac
 [ -s SCRATCH/out/tm/${v}_${rep}.json ] && v2=${v}b || v2=$v; mkdir -p SCRATCH/out/tm; python rq.py REPO/tools/GHOST SCRATCH/geo/egg_coat.geo 1 meters SCRATCH/out/tm/${v2}_${rep}.json rhs=auto dense=0 $e > SCRATCH/out/tm/${v2}_${rep}.log 2>&1; done; done
echo done > tm.done
