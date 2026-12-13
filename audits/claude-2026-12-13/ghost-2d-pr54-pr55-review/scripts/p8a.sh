#!/bin/bash
# Timing-sensitive probes, one process at a time.
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
# D. Codex's own benchmark script, 8,595 unknowns, compressed only, fresh processes, rotated
cd $R/t/p55/tools/GHOST
for r in 0 1; do for m in separate memory disk; do
  /usr/bin/time -v python scripts/benchmark_twod_asymmetric.py sheet384 compressed --sheet-pair $m > $R/cx/sheet384_${m}_r$r.json 2> $R/cx/sheet384_${m}_r$r.err
done; done
# F. contact-mode fit cost (PR 54 claim), compressed only
cd $R/s
for r in 0 1; do for g in bodies600 bodies100mm; do for t in main p54; do
  python hx.py $R/t/$t/tools/GHOST $R/geo/$g.geo 1 meters compressed $R/out/F_${g}_${t}_r$r.json exp=contact threads=1 > /dev/null 2>&1
done; done; done
# A. RSS timelines at 15k
for c in disk separate memory; do
  python hx.py $R/t/p55/tools/GHOST $R/geo/sc3850.geo 44.000000 meters compressed $R/out/A_sc3850_$c.json threads=1 pair=$c rsstrace=1 > /dev/null 2>&1
done
