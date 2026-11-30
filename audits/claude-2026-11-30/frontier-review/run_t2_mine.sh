#!/bin/bash
# GRIM_ROOT=<main 394f782 export> bash run_t2_mine.sh   -> results/t2/*.{json,npz,tree.json}
export PYTHONPATH=../../claude-2026-11-29/discretization-study/vendor OPENBLAS_NUM_THREADS=2
mkdir -p results/t2
run() { tag=$1; shift; [ -f results/t2/$tag.tree.json ] || python3 tree.py results/t2/$tag.tree.json python3 t2_job.py "$@" results/t2/$tag 2>&1 | tail -2 | cut -c1-200; }
for cg in "rep3 5" "uniq3 5" "mix5 5" "near 5" "overlap 5" "cluster7 5" "cluster7 10"; do set -- $cg; c=$1; g=$2
  run mono_${c}_${g}_8_12 mono $c $g 8 12; run mono_${c}_${g}_12_16 mono $c $g 12 16
  for t in 1e-3 1e-4; do run tmap_${c}_${g}_$t tmap $c $g $t; run ghost_${c}_${g}_$t ghost $c $g $t; done
done
for t in 1e-3 1e-4; do run group_overlap_5_$t group overlap 5 $t; run group_near_5_$t group near 5 $t; done
