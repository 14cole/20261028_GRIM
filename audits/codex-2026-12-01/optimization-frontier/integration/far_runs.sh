#!/usr/bin/env bash
set -eu
: "${GRIM_ROOT:?point to main 3087561}"
: "${AIRFOIL:?point to the repository airfoil.geo}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cpu=${TEST_CPU:-1}
for pair in 'airfoil 1' 'airfoil 2' 'strip 1'; do
    read -r fixture degree <<< "$pair"
    f="results/far-${fixture}-p${degree}"
    if ! test -s "$f.summary.json"; then taskset -c "$cpu" python run.py "$fixture" base "$f" --degree "$degree" --far-budget --profile > "$f.log" 2>&1; fi
done
