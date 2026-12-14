#!/bin/bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
G=SCRATCH/geo; O=SCRATCH/out; cd SCRATCH/s
for T in main p56; do P=SCRATCH/t/$T/tools/GHOST
 for e in standard contact both; do
  for it in rotated80:1.46 n5_cw_m25:1 rt_t0.1:1.46; do g=${it%%:*}; f=${it##*:}
   [ -s $O/u56_${g}_${e}_$T.json ] || python hx.py $P $G/$g.geo $f meters audit $O/u56_${g}_${e}_$T.json exp=$e opcheck=0 save=$O/u56_${g}_${e}_$T.npz > /dev/null 2>&1
  done
  [ -s $O/u56_d_three_${e}_$T.json ] || python hx.py $P $G/d_three.geo 1 meters compressed $O/u56_d_three_${e}_$T.json exp=$e save=$O/u56_d_three_${e}_$T.npz > /dev/null 2>&1
 done
 # weighted, one transmitting interface / conductors: must be unchanged
 for it in egg_coat:1 circ_mag:1; do g=${it%%:*}; f=${it##*:}; [ -f $G/$g.geo ] && python hx.py $P $G/$g.geo $f meters compressed $O/u56_${g}_weighted_$T.json exp=weighted save=$O/u56_${g}_weighted_$T.npz > /dev/null 2>&1; done
done
