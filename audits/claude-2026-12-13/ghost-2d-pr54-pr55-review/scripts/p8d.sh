#!/bin/bash
R=SCRATCH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd $R/t/p55/tools/GHOST
for r in 0 1; do for m in separate memory disk; do
  python scripts/benchmark_twod_asymmetric.py sheet384 compressed --sheet-pair $m > $R/cx/sheet384_${m}_r$r.json 2> $R/cx/sheet384_${m}_r$r.err
done; done
for m in memory disk; do python scripts/benchmark_twod_asymmetric.py sheet192 audit --sheet-pair $m > $R/cx/sheet192_audit_$m.json 2> $R/cx/sheet192_audit_$m.err; done
cd $R/t/main/tools/GHOST; python scripts/benchmark_twod_asymmetric.py sheet384 compressed > $R/cx/sheet384_main_r0.json 2> $R/cx/sheet384_main_r0.err
