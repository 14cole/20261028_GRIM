#!/usr/bin/env bash
set -eu
: "${GRIM_ROOT:?point to main 3087561}"
: "${AIRFOIL:?point to the repository airfoil.geo (shared driver)}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cpu=${TEST_CPU:-1}
for order in '4 trial base' '5 base trial'; do
 read -r round a b <<< "$order"
 for mode in "$a" "$b"; do
     f="results/strip-$mode-$round"
     if ! test -s "$f.summary.json"; then taskset -c "$cpu" python run.py strip "$mode" "$f" > "$f.log" 2>&1; fi
 done
done
