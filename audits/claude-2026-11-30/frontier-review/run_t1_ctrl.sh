#!/bin/bash
# Prospective all-dimension controller (rule written here before the runs): fixed third order,
# coarse = (lambda/5, 4 layers, faces x1), fine = (lambda/8, 8 layers, both gap faces x2); publish fine if change <= target/2.
# GRIM_ROOT=<main 394f782 export> bash run_t1_ctrl.sh
export OPENBLAS_NUM_THREADS=2; mkdir -p results/t1c
FS=$(python3 -c "import json;print(repr(json.load(open('results/t1_fstar.json'))['fstar_8_10']))"); FN=$(python3 -c "print(repr($FS*1.001))")
run() { tag=$1; shift; [ -f results/t1c/$tag.tree.json ] || python3 tree.py results/t1c/$tag.tree.json python3 t1_job.py "$@" results/t1c/$tag 2>&1 | tail -2 | cut -c1-200; }
for fg in "star $FS" "near $FN"; do set -- $fg; run ${1}_coarse fixed $2 5 4 1 1; run ${1}_fine fixed $2 8 8 2 2; done
export HELD_GAP=0.0001
run gap01_coarse fixed 3.0 5 4 1 1; run gap01_fine fixed 3.0 8 8 2 2; run gap01_ref_a fixed 3.0 8 12 4 4; run gap01_ref_b fixed 3.0 10 14 8 8
export HELD_GAP=0.00002
run gap002_coarse fixed 3.0 5 4 1 1; run gap002_fine fixed 3.0 8 8 2 2; run gap002_ref_a fixed 3.0 8 12 4 4; run gap002_ref_b fixed 3.0 10 14 8 8
