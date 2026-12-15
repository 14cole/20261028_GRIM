#!/bin/bash
# Fresh process per run, order B1 A1 A2 B2 (the Windows block used A1 B1 B2 A2).
cd SCRATCH/s
for run in B1:p63 A1:main A2:main B2:p63; do
  n=${run%%:*}; t=${run##*:}
  python3 sweep63.py SCRATCH/t/$t/tools/GHOST SCRATCH/out/sw/$n > SCRATCH/out/sw/$n.log 2>&1; echo "$n exit $?" >> SCRATCH/out/sw/done.txt
done
touch SCRATCH/out/sw/alldone
