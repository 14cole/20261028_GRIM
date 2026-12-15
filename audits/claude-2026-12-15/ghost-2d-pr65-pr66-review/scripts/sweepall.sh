#!/bin/bash
# Stock airfoil sweep, fresh process per run, order B1 A1 A2 B2 (A = main 1b0771f, B = PR #66 cd467c8).
cd SCRATCH/s
for run in B1:p66 A1:main A2:main B2:p66; do
  n=${run%%:*}; t=${run##*:}
  python3 sweep63.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/sw/$n > SCRATCH/out/sw/$n.log 2>&1; echo "$n exit $?" >> SCRATCH/out/sw/done.txt
done
touch SCRATCH/out/sw/alldone
