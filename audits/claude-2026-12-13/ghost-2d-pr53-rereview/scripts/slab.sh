#!/bin/bash
# stacked-slab series on the old and new commits: slab.sh "h ..." "trees" "modes"
cd WORK/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for h in $1; do for t in $2; do for e in $3; do
  python hx.py WORK/t/$t/tools/GHOST WORK/geo/s4_$h.geo 1 meters ${METHOD:-compressed} WORK/out/slab_${h}_${t}_$e.json exp=$e step=30 > /dev/null 2>&1; done; done; done
