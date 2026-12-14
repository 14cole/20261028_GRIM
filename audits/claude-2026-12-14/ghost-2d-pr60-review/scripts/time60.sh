#!/bin/bash
# timed comparison, one process at a time, alternating order. usage: time60.sh
export GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; O=SCRATCH/out/time; mkdir -p $O; G=SCRATCH/geo
run() { g=$1; thr=$2; cfg=$3; rep=$4; shift 4; export OMP_NUM_THREADS=$thr OPENBLAS_NUM_THREADS=$thr MKL_NUM_THREADS=$thr
  case $cfg in main) P=SCRATCH/t/main/tools/GHOST; E=;; off) P=SCRATCH/t/p60/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:0;; on) P=SCRATCH/t/p60/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:1;; proto) P=SCRATCH/t/p60/tools/GHOST; E="env=GHOST_HMATRIX_PROJECTION_CHECK:1 proto=rowcrc";; esac
  t=$O/${g}_t${thr}_${cfg}_$rep$TAGX.json; [ -s $t ] || python hx.py $P $G/$g.geo 4.342857 meters compressed $t threads=$thr step=30 $E "$@" > /dev/null 2>&1; }
for rep in 1 2; do for g in sc3850 sc5600 sc7700; do
  if [ $rep = 1 ]; then order="main off on proto"; else order="proto on off main"; fi
  for c in $order; do run $g 4 $c $rep; done; done; done
for rep in 1 2; do if [ $rep = 1 ]; then order="on main off"; else order="off main on"; fi; for c in $order; do run sc3850 1 $c $rep; done; done
TAGX=_disk; for rep in 1 2; do if [ $rep = 1 ]; then order="main on"; else order="on main"; fi; for c in $order; do run sc7700 4 $c $rep pair=disk; done; done
echo done > $O/done
