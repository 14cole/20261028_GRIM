#!/bin/bash
# usage: q60.sh main|off|on    regression matrix: main, PR 60 projection disabled, PR 60 projection enabled
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
C=$1; G=SCRATCH/geo; O=SCRATCH/out/reg; mkdir -p $O; cd SCRATCH/s
case $C in main) P=SCRATCH/t/main/tools/GHOST; M=compressed; E=;; off) P=SCRATCH/t/p60/tools/GHOST; M=compressed; E="env=GHOST_HMATRIX_PROJECTION_CHECK:0";; on) P=SCRATCH/t/p60/tools/GHOST; M=audit; E="env=GHOST_HMATRIX_PROJECTION_CHECK:1";; esac
a() { g=$1; f=$2; tag=$3; shift 3; [ -s $O/${tag}_$C.json ] || python hx.py $P $G/$g.geo $f meters $M $O/${tag}_$C.json opcheck=0 save=$O/${tag}_$C.npz $E "$@" > /dev/null 2>&1; }
for g in rotated80 rt_t0 rt_t0.233 rt_t2.9 rt_g5e-6 rt_g3e-4 rt_hi rt_100 rt_lossy rt_mag rt_three rt_core; do a $g 1.46 std_$g; a $g 1.46 w_$g exp=weighted; done
for g in rt_g5e-6 rt_three rt_core; do a $g 1.46 c_$g exp=contact; a $g 1.46 b_$g exp=both; done
a rt_n90 1.46 std_p2 degree=2; a rt_n90 1.46 w_p3 degree=3 exp=weighted; a rt_n90 1.46 std_p3 degree=3
for g in bodies600 bodies100mm bridge60 bridge600 tilted60 d_three d_unequal d_nested n5_cw_m9 n5_cw_m25 n5_cw_m25l n5_cw_m100 n3_ccw_m9 c_two c_base c_gap c_hi c_lossy c_mag c_rot egg_coat circ_mag sheet40 sheet100 sheet4m20j s48_40 se_20_0 se_40_-5; do a $g 1 std_$g; done
for g in bridge60 d_three n5_cw_m25 c_base c_two egg_coat; do a $g 1 w_$g exp=weighted; a $g 1 b_$g exp=both; done
for g in sheet40 bridge60 c_base se_20_0 tilted60; do a $g 1 pm_$g pair=memory; a $g 1 pd_$g pair=disk; done
a sheet40 1 pd_w_sheet40 pair=disk exp=weighted; a bridge60 1 pd_w_bridge60 pair=disk exp=weighted
a sc380 4.342857 std_sc380; a sc770 4.342857 std_sc770; a sc1150 4.342857 std_sc1150
a rotated80 1.46 bi_rotated80 bistatic=10 step=30; a bridge60 1 bi_bridge60 bistatic=10 step=30; a sc380 4.342857 bi_sc380 bistatic=10 step=30
a rt_t0.233 3 f3_rt; a rt_t0.233 0.3 f03_rt; a bodies600 2 f2_bodies600 degree=2; a sheet40 1 p3_sheet40 degree=3 pair=disk
echo done > $O/done_$C
