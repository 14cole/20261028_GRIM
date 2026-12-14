#!/bin/bash
# timed comparison old head (81b8aed) vs new head (996f167), one process at a time, alternating order
export GHOST_2D_MIRROR_LU=0
cd SCRATCH/s; O=SCRATCH/out/time; G=SCRATCH/geo
run() { g=$1; thr=$2; cfg=$3; rep=$4; shift 4; export OMP_NUM_THREADS=$thr OPENBLAS_NUM_THREADS=$thr MKL_NUM_THREADS=$thr
  case $cfg in oldon) P=SCRATCH/t/old/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:1;; oldoff) P=SCRATCH/t/old/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:0;; newon) P=SCRATCH/t/new/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:1;; newoff) P=SCRATCH/t/new/tools/GHOST; E=env=GHOST_HMATRIX_PROJECTION_CHECK:0;; main) P=SCRATCH/t/main/tools/GHOST; E=;; esac
  t=$O/${g}_t${thr}_${cfg}_$rep$TAGX.json; [ -s $t ] || python hx.py $P $G/$g.geo 4.342857 meters compressed $t threads=$thr step=30 save=${t%.json}.npz $E "$@" > /dev/null 2>&1; }
for rep in 1 2; do
  if [ $rep = 1 ]; then order="oldon newon newoff"; else order="newoff newon oldon"; fi
  TAGX=; for c in $order; do run sc3850 1 $c $rep; done
  for g in sc3850 sc5600 sc7700; do for c in $order; do run $g 4 $c $rep; done; done
  TAGX=_disk; for c in $order; do run sc7700 4 $c $rep pair=disk; done
  if [ $rep = 1 ]; then order="oldoff newoff"; else order="newoff oldoff"; fi
  for c in $order; do run sc7770 4 $c $rep pair=disk; done; TAGX=
done
TAGX=_crc; run sc7700 4 newon 1 crcprobe=1; run sc7700 1 newon 1 crcprobe=1; TAGX=_crcdisk; run sc7700 4 newon 1 crcprobe=1 pair=disk
echo done > $O/done
