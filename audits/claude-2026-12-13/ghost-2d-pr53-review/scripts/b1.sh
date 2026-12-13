#!/bin/bash
# batch 1 (one core): rotation sweep of the contact rule, repeatability of the curved near-contact case
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for a in 0 5 10 20 30 45 60 75 90; do python rot.py WORK/geo/bridge60.geo WORK/geo/rot_bridge60_$a.geo $a; python rot.py WORK/geo/bodies600.geo WORK/geo/rot_bodies600_$a.geo $a
  for c in bridge60 bodies600; do python hx.py PR53/tools/GHOST WORK/geo/rot_${c}_$a.geo 1 meters compressed WORK/out/rot_${c}_${a}.json exp=contact step=30 > /dev/null 2>&1; done; done
for k in 1 2 3 4; do for e in standard weighted; do python hx.py PR53/tools/GHOST WORK/geo/r_hug.geo 1 meters compressed WORK/out/rep_hug_${e}_$k.json exp=$e step=30 > /dev/null 2>&1; done; done
