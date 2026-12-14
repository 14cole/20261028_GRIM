#!/bin/bash
# usage: q56.sh TREE   (weighted audits against same-mesh dense LU, 144 columns)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
T=$1; P=SCRATCH/t/$T/tools/GHOST; G=SCRATCH/geo; O=SCRATCH/out; cd SCRATCH/s
h() { python hx.py "$@" > /dev/null 2>&1; }
a() { g=$1; f=$2; tag=$3; shift 3; [ -s $O/w56_${tag}_$T.json ] || h $P $G/$g.geo $f meters audit $O/w56_${tag}_$T.json exp=weighted opcheck=0 save=$O/w56_${tag}_$T.npz "$@"; }
a rotated80 1.46 rotated80
for t in 0 0.1 0.233 0.5 0.785 1.2 2.9; do a rt_t$t 1.46 t$t; done
for g in 5e-6 2e-5 3e-4 2e-3 2e-2; do a rt_g$g 1.46 g$g; done
for g in hi 100 lossless lossy mag same three core; do a rt_$g 1.46 $g; done
a rt_t0.233 3 f3; a rt_t0.233 6 f6; a rt_t0.233 0.3 f0.3
a rt_n90 1.46 p2 degree=2; a rt_n90 1.46 p3 degree=3; a rotated80 1.46 rotated80_p2 degree=2
for g in bodies600 bodies100mm bridge60 bridge600 tilted60 d_three d_unequal n5_cw_m9 n5_cw_m25 c_two c_base sheet40; do a $g 1 $g; done
a sc380 4.342857 sc380
