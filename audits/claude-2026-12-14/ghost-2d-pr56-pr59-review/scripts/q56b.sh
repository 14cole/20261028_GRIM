#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
T=$1; P=SCRATCH/t/$T/tools/GHOST; G=SCRATCH/geo; O=SCRATCH/out; cd SCRATCH/s
h() { python hx.py "$@" > /dev/null 2>&1; }
a() { g=$1; f=$2; tag=$3; shift 3; [ -s $O/w56_${tag}_$T.json ] || h $P $G/$g.geo $f meters audit $O/w56_${tag}_$T.json exp=weighted opcheck=0 save=$O/w56_${tag}_$T.npz "$@"; }
for t in 0.03 0.06 0.08 0.12 0.15 0.19 0.3 0.4; do a rt_t$t 1.46 t$t; done
a rt_t0.1g3e-4 1.46 t0.1g3e-4; a rt_t0.1hi 1.46 t0.1hi; a rt_t0.1 3 t0.1f3; a rt_t0.1 0.7 t0.1f0.7
a rt_three 1.46 three
