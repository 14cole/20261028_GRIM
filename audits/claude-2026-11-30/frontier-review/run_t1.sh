#!/bin/bash
# GRIM_ROOT=<main 394f782 export> bash run_t1.sh   -> results/t1/*.{json,npz,tree.json}
export OPENBLAS_NUM_THREADS=2; mkdir -p results/t1
FS=$(python3 -c "import json;print(repr(json.load(open('results/t1_fstar.json'))['fstar_8_10']))")
FN=$(python3 -c "print(repr($FS*1.001))")
run() { tag=$1; shift; [ -f results/t1/$tag.tree.json ] || python3 tree.py results/t1/$tag.tree.json python3 t1_job.py "$@" results/t1/$tag 2>&1 | tail -2 | cut -c1-220; }
for fg in "3 3.0" "star $FS" "near $FN"; do set -- $fg; n=$1; g=$2
  for a in standard 1e-3 1e-4; do run auto_${n}_$a auto $g $a; done
  run ref_${n}_5_8 fixed $g 5 8 1 1; run ref_${n}_8_12 fixed $g 8 12 1 1; run ref_${n}_u160 uniform $g 160
done
for h in 5 8; do for l in 0 4 8 12; do run grid_3_${h}_${l}_1_1 fixed 3.0 $h $l 1 1; done; done
for f in "2 2" "4 4" "2 1" "4 1"; do set -- $f; run grid_3_5_8_$1_$2 fixed 3.0 5 8 $1 $2; done
