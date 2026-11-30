#!/bin/bash
# MAIN=<0ebf027 checkout> PATCHED=<same with candidate.patch> bash run_p1.sh
mkdir -p results/p1b
for tree in main patched; do
 root=$MAIN; [ $tree = patched ] && root=$PATCHED
 for c in steep_2.5_2 steep_2.5_4 steep_15_2 steep_15_4 mild_2.5_2 mild_2.5_4 mild_15_2 mild_15_4; do
  p=results/p1b/${tree}__$c; [ -f $p.json ] || [ -f $p.fail ] || GRIM_ROOT=$root timeout 300 python3 p1_case.py $c $p > $p.log 2>&1 || echo "exit $? (124 = no result in 300 s)" > $p.fail
 done
done
for rep in 1 2 3; do for tree in main patched; do
 root=$MAIN; [ $tree = patched ] && root=$PATCHED
 for c in plain_notch_w20 plain_notch_c8 plain_twin_w20 plain_twin_w18 plain_coated_tri_w20 plain_junction_w20 plain_diel_pent_w20 plain_wedge_w20 plain_gap_w20 plain_mixed15_w20; do
  p=results/p1b/${tree}__${c}__$rep; [ -f $p.json ] || GRIM_ROOT=$root timeout 600 python3 p1_case.py $c $p > $p.log 2>&1 || echo "exit $?" > $p.fail
 done
done; done
