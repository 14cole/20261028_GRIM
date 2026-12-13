#!/bin/bash
# large-scale series: scale.sh R CASE "factor:configs ..."   (panel counts and frequency scaled together; compressed only)
R=$1; c=$2; cd $R/s; export OMP_NUM_THREADS=${THREADS:-1} OPENBLAS_NUM_THREADS=${THREADS:-1} MKL_NUM_THREADS=${THREADS:-1}
for item in $3; do
  IFS=: read s cfgs <<< "$item"; g=$R/geo/$c.geo; [ $s != 1 ] && g=$R/geo/${c}_x$s.geo
  for e in ${cfgs//,/ }; do
    python hx.py $R/t/p53/tools/GHOST $g $s meters compressed $R/out/scale${TAG}_${c}_x${s}_$e.json exp=$e threads=${THREADS:-1} save=$R/out/scale${TAG}_${c}_x${s}_$e.npz > /dev/null 2>&1
  done
done
