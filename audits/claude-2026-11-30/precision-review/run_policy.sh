#!/bin/bash
# GRIM_ROOT=<0ebf027> bash run_policy.sh      one fresh process per publication attempt
mkdir -p results/policy results/grading
for spec in notch:w20 notch:w8 notch:c8 twin:w20 twin:w18 coated_tri:w20 junction:w20 diel_pent:w20 wedge:w20; do
 f=${spec%%:*}; e=${spec##*:}
 for t in 1e-3 1e-4; do for r in S A B; do
  p=results/policy/${r}_${f}_${e}_${t}; [ -f $p.json ] || timeout 1800 python3 job.py $r $f $e $t $p > $p.log 2>&1 || echo "exit $?" >> $p.log
 done; done
done
for f in twin gap junction mixed15; do for t in 1e-3 1e-4; do for L in 0 2 4 8 12; do
  p=results/grading/S_${f}_w20_${t}_L${L}; [ -f $p.json ] || timeout 1800 python3 job.py S $f w20 $t $p $L > $p.log 2>&1 || echo "exit $?" >> $p.log
done; done; done
