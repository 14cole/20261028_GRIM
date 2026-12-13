#!/bin/bash
# all-row accuracy audit: six stress cases x {main, standard, contact, weighted, both}. usage: audit6.sh R "cases"
R=$1; cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for c in $2; do
  f=1; u=meters; [ $c = foil2 ] && { f=1.35; u=inches; }
  python hx.py $R/t/main/tools/GHOST $R/geo/$c.geo $f $u audit $R/out/audit_${c}_main.json > /dev/null 2>&1
  for e in standard contact weighted both; do python hx.py $R/t/p53/tools/GHOST $R/geo/$c.geo $f $u audit $R/out/audit_${c}_$e.json exp=$e > /dev/null 2>&1; done
done
