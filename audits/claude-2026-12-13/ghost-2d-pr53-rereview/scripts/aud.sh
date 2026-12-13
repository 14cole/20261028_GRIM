#!/bin/bash
# six-case audit on the new commit: aud.sh "cases" "modes"
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for c in $1; do f=1; u=meters; [ $c = foil2 ] && { f=1.35; u=inches; }
  for e in $2; do python hx.py NEW/tools/GHOST WORK/geo/$c.geo $f $u audit WORK/out/audit_${c}_$e.json exp=$e > /dev/null 2>&1; done; done
