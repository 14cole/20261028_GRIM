#!/bin/bash
# Whole jobs in fresh processes, one at a time.  STOCK, PATCHED, ALLPAIR as in run_pairs.sh.
R=results; SV=../../claude-2026-11-30/survey-rebuttal; SA=../sparse-assembly; cp -n $SV/tree.py . 2>/dev/null
root() { case $1 in stock) echo $STOCK;; patched) echo $PATCHED;; allpair) echo $ALLPAIR;; esac; }
run() { t=$1; v=$2; shift 2; [ -f $R/$t.json ] || GRIM_ROOT=$(root $v) python tree.py $R/$t.tree.json python "$@" $R/$t 2>&1 | cut -c1-400; }
for v in patched allpair stock; do run held_5_8_$v $v $SV/job.py ghostfix held - 3 5 8; run held_8_12_$v $v $SV/job.py ghostfix held - 3 8 12; done
for i in 1 2 3; do for v in stock patched allpair; do
  run t_mixed24_${v}_$i $v $SA/job.py shipping mixed 24 40 fixed 4
  run t_shells_${v}_$i $v $SA/job.py shipping $SA/inputs/two_shells.geo 10 0 fixed 4
  run t_heldauto_${v}_$i $v $SV/job.py auto held - 3 standard
done; done
