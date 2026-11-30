#!/bin/bash
# Clean timing rerun of the ordinary first-order cases, nothing else running.  MAIN=... PATCHED=... bash run_p1_plain.sh -> results/p1c
mkdir -p results/p1c
for rep in 1 2 3 4 5; do for tree in main patched; do
 root=$MAIN; [ $tree = patched ] && root=$PATCHED
 for c in plain_notch_w20 plain_notch_c8 plain_twin_w20 plain_twin_w18 plain_coated_tri_w20 plain_junction_w20 plain_diel_pent_w20 plain_wedge_w20 plain_gap_w20 plain_mixed15_w20; do
  p=results/p1c/${tree}__${c}__$rep; [ -f $p.json ] || GRIM_ROOT=$root timeout 600 python3 p1_case.py $c $p > $p.log 2>&1 || echo "exit $?" > $p.fail
 done
done; done
