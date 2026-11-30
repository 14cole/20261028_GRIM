#!/bin/bash
# GRIM_ROOT=<main 394f782 export> bash run_a.sh  -> results/a/*.{json,npz,tree.json}
export PYTHONPATH=../../claude-2026-11-29/discretization-study/vendor OPENBLAS_NUM_THREADS=2; mkdir -p results/a
run() { [ -f results/a/$1.json ] || python3 tree.py results/a/$1.tree.json python3 parta.py $1 results/a/$1 2>&1 | tail -2 | cut -c1-260; }
for j in a1_n66 a1_n88 a1_g68 a1_g34 a1_s95 a1_refg5 a1_refg8 a1_refn; do run $j; done
run a2_u
for off in 0 0.001; do for j in a2_def_8_8 a2_def_10_10 a2_rand_10_10 a2_rand_12_12 a2_refg; do run ${j}_$off; done; done
for g in 0.3 0.06; do for v in q32 q64 proj projgrade refg5 refg8 refn; do run a3_${g}_$v; done; done
