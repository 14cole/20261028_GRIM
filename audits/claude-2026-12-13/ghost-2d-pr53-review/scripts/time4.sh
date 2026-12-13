#!/bin/bash
# Codex's four timing rows, fresh process per run, rotated order: time4.sh R ROUNDS  (run with nothing else on the machine)
R=$1; cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cfgs=(main standard contact weighted both)
for round in $(seq 1 $2); do
  for c in bridge60 bodies600 bodies100mm foil2; do
    f=1; u=meters; [ $c = foil2 ] && { f=1.35; u=inches; }
    for i in 0 1 2 3 4; do
      e=${cfgs[$(( (i + round) % 5 ))]}; root=$R/t/p53; [ $e = main ] && root=$R/t/main
      python hx.py $root/tools/GHOST $R/geo/$c.geo $f $u compressed $R/out/time_${c}_${e}_$round.json exp=$e > /dev/null 2>&1
    done
  done
done
