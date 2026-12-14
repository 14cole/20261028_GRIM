#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
T=$1; P=SCRATCH/t/$T/tools/GHOST; G=SCRATCH/geo; O=SCRATCH/out; cd SCRATCH/s
h() { python hx.py "$@" > /dev/null 2>&1; }
a() { g=$1; f=$2; tag=$3; shift 3; [ -s $O/w56_${tag}_$T.json ] || h $P $G/$g.geo $f meters audit $O/w56_${tag}_$T.json exp=weighted opcheck=0 save=$O/w56_${tag}_$T.npz "$@"; }
for n in m40 m100 m25l m60; do a n5_cw_$n 1 n5_$n; done
a n5_cw_m25 0.6 n5_m25_f0.6; a n5_cw_m25 1.7 n5_m25_f1.7; a n5_cw_m25 1 n5_m25_s1 step=1
