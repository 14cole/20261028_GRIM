cd $S/r37
for rep in 1 2; do
  case $rep in 1) order="base sched nat both";; 2) order="both nat sched base";; esac
  for arm in $order; do python3 -B s/sw.py $S/r37/t/$arm $S/r37/ev/fixtures/magnet.geo 13.68 magnet-13.68-$arm-$rep $S/r37/out/sw 2>&1 | tail -1; done
done
python3 -B s/aud2.py $S/r37/t/base out/aud2.jsonl compressed 10 $S/r37/ev/fixtures/coat.geo
python3 -B s/aud2.py $S/r37/t/base out/aud2.jsonl compressed 10 $S/r37/fx/duo.geo $S/r37/ev/fixtures/magnet.geo $S/r37/ev/fixtures/pair.geo
