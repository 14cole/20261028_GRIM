cd $S/r37
for rep in 1 2 3; do
  case $rep in 1) order="base nat sched both";; 2) order="both sched nat base";; 3) order="sched base both nat";; esac
  for cap in 3.40 13.68 2.00; do
    for arm in $order; do python3 -B s/sw.py $S/r37/t/$arm $S/r37/fx/duo.geo $cap duo-$cap-$arm-$rep $S/r37/out/sw 2>&1 | tail -1; done
  done
done
