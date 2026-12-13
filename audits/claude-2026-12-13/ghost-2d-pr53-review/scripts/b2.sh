#!/bin/bash
# batch 2 (one core): alternative fit multipliers (pre,power,cap) against dense
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for c in bodies600:1:meters bodies100mm:1:meters foil2:1.35:inches r_thin:1:meters r_far:1:meters; do IFS=: read g f u <<< "$c"
  for w in .5,.5,8 1,.5,8 .5,.5,64 1,.5,1e6 1,1,8 1,1,64 1,1,1e6; do
    python hx.py PR53/tools/GHOST WORK/geo/$g.geo $f $u audit WORK/out/wt_${g}_$w.json exp=weighted weight=$w step=30 > /dev/null 2>&1; done; done
