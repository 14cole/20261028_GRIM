#!/bin/bash
# contact-rule robustness battery: rob.sh R "name:gen args:freq ..."  -> audits in standard, contact, both (12 angles)
R=$1; cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
while read name freq gen; do
  [ -z "$name" ] && continue
  python gen.py $gen > /dev/null 2>&1 < /dev/null || { echo "GEN FAIL $name"; continue; }
  for e in ${MODES:-standard contact both}; do
    python hx.py $R/t/p53/tools/GHOST $R/geo/r_$name.geo $freq meters audit $R/out/rob_${name}_$e.json exp=$e step=30 > /dev/null 2>&1 < /dev/null
  done
done
