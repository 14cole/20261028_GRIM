#!/bin/bash
cd SCRATCH/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
while pgrep -f -- "trun.sh l[3456].txt|chain4.sh" > /dev/null; do sleep 15; done
T=W/rev/tools/GHOST; O=SCRATCH/out/rec
[ -s $O/egg26_fail2.json ] || timeout 3000 python rec.py $T SCRATCH/geo/egg_coat.geo 2.6 meters $O/egg26_fail2.json budget=6 fail=2 > $O/egg26_fail2.log 2>&1
[ -s $O/egg26_fail2_densefail.json ] || timeout 3000 python rec.py $T SCRATCH/geo/egg_coat.geo 2.6 meters $O/egg26_fail2_densefail.json budget=6 fail=2 densefail=1 > $O/egg26_fail2_densefail.log 2>&1
bash trun.sh lb.txt 1 SCRATCH/out/bench rq.py
echo finished > SCRATCH/out/chain3.done
