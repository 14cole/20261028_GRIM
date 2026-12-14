#!/bin/bash
# Timed: weighted compression, main vs PR 56, 1 thread, one process at a time, rotated order, 2 repeats.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; O=SCRATCH/out
for r in 0 1; do for it in rt_big:7.4 rt_three_big:5; do g=${it%%:*}; f=${it##*:}
  if [ $r = 0 ]; then order="main p56"; else order="p56 main"; fi
  for T in $order; do o=$O/t56_${g}_${T}_r$r; python hx.py SCRATCH/t/$T/tools/GHOST SCRATCH/geo/$g.geo $f meters compressed $o.json exp=weighted threads=1 rows=64 save=$o.npz > /dev/null 2>&1; done
done; done
o=$O/t56_rt_big_p56_standard; python hx.py SCRATCH/t/p56/tools/GHOST SCRATCH/geo/rt_big.geo 7.4 meters compressed $o.json exp=standard threads=1 rows=64 save=$o.npz > /dev/null 2>&1
