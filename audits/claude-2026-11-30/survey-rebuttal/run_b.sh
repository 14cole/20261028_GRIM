#!/bin/bash
# GRIM_ROOT=<main 394f782 export> bash run_b.sh   -> results/b/*.{json,npz,tree.json}
export OPENBLAS_NUM_THREADS=2; mkdir -p results/b
[ -f results/b/fstar_oblique.json ] || python3 job.py fstar oblique 2.6 5.0 results/b/fstar_oblique
FS=$(python3 -c "import json;print(repr(json.load(open('results/b/fstar_oblique.json'))['fstar']))")
FN=$(python3 -c "print(repr($FS*1.001))"); FO=$(python3 -c "print(repr($FS*1.03))")
run() { local t=$1; shift; [ -f results/b/$t.tree.json ] || python3 tree.py results/b/$t.tree.json python3 job.py "$@" results/b/$t 2>&1 | tail -2 | cut -c1-230; }
CASES="held:-:3.0:held_3 oblique:-:3.0:oblique_3 oblique:-:$FS:oblique_star oblique:-:$FN:oblique_near oblique:-:$FO:oblique_off tri:real:3.0:tri_3"
for c in $CASES; do IFS=: read fx var g tag <<< "$c"
  for t in standard 1e-3 1e-4; do run auto_${tag}_$t auto $fx $var $g $t; done
  for t in 1e-3 1e-4; do run ladder_${tag}_$t ladder $fx $var $g $t; done
  run ref_${tag}_g5 ghostfix $fx $var $g 5 8; run ref_${tag}_g8 ghostfix $fx $var $g 8 12
done
for tag in oblique_star oblique_near; do g=$FS; [ $tag = oblique_near ] && g=$FN; run ladder_${tag}_unguarded ladder oblique - $g 1e-3 noguard; done
for v in reversed same12 noseam air; do run ctl_multi_$v multi tri $v 3.0 8 10; run ctl_ghost_$v ghostfix tri $v 3.0 8 12; done
run ctl_multi_real multi tri real 3.0 8 10
run top_tri_3 multi tri real 3.0 12 16
run top_held_3 multi held - 3.0 10 14; run top_oblique_3 multi oblique - 3.0 10 14; run top_oblique_off multi oblique - $FO 10 14
