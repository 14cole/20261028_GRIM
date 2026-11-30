#!/bin/bash
# bash run_t2_codex.sh <scratch copy of Codex multipole tree> <main checkout>
# Runs Codex's unmodified multipole/proxy/direct_moments.py on my literal inputs (already copied to multipole/local).
X=$1; M=$2; mkdir -p results/t2cx
for cg in "rep3 5" "uniq3 5" "mix5 5" "near 5" "overlap 5" "cluster7 5" "cluster7 10"; do set -- $cg; c=$1; g=$2
  for ls in "8 12" "12 24" "16 48"; do set -- $ls; L=$1; s=$2; tag=${c}_${g}_l${L}_s${s}
    [ -f results/t2cx/$tag.tree.json ] && continue
    python3 tree.py results/t2cx/$tag.tree.json python3 $X/proxy/direct_moments.py $M $c $L $s $g > results/t2cx/$tag.log 2>&1
    tail -1 results/t2cx/$tag.log | cut -c1-160
    for e in npz json; do f=$X/proxy/results/$c-$g-l$L-s$s-q32.$e; [ -f $f ] && cp $f results/t2cx/$tag.$e; done
  done
done
