#!/bin/bash
# Codex's reproduction commands on the new head, projection disabled and enabled
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cd SCRATCH/t/new/tools/GHOST; O=SCRATCH/out/codex
c() { tag=$1; shift; for e in 0 1; do [ -s $O/${tag}_$e.json ] || GHOST_HMATRIX_PROJECTION_CHECK=$e python scripts/benchmark_twod_asymmetric.py "$@" > $O/${tag}_$e.json 2> $O/${tag}_$e.err; done; }
c foil2 foil2 audit; c rotated80w rotated80 audit --experiment weighted; c sheet40p3disk sheet40 audit --degree 3 --sheet-pair disk; c kite3 kite3 audit
c trap2 trap2 audit; c slabs4both slabs4 audit --experiment both; c bodies600w bodies600 audit --experiment weighted; c bodies600 bodies600 audit
echo done > $O/done
