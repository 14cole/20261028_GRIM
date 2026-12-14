#!/bin/bash
# Codex's own benchmark commands on main, PR 60 disabled and enabled
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
until [ -f SCRATCH/out/q_e2.list.done ]; do sleep 20; done
O=SCRATCH/out/codex
job() { cfg=$1; tag=$2; shift 2; case $cfg in main) P=SCRATCH/t/main/tools/GHOST; V=0;; off) P=SCRATCH/t/p60/tools/GHOST; V=0;; on) P=SCRATCH/t/p60/tools/GHOST; V=1;; esac
  cd $P; if [ $cfg = main ]; then python scripts/benchmark_twod_asymmetric.py "$@" > $O/${tag}_$cfg.json 2> $O/${tag}_$cfg.err; else GHOST_HMATRIX_PROJECTION_CHECK=$V python scripts/benchmark_twod_asymmetric.py "$@" > $O/${tag}_$cfg.json 2> $O/${tag}_$cfg.err; fi; }
for cfg in main off on; do job $cfg foil2 foil2 audit & job $cfg kite3 kite3 audit & job $cfg rotated80w rotated80 audit --experiment weighted & wait; job $cfg sheet40d sheet40 audit --sheet-pair disk; done
echo done > $O/done
