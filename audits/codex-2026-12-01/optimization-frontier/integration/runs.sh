#!/usr/bin/env bash
set -eu
: "${GRIM_ROOT:?point to main 3087561}"
: "${AIRFOIL:?point to the repository airfoil.geo}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cpu=${TEST_CPU:-1}
for fixture in airfoil strip; do
    for mode in base trial; do
        f="results/$fixture-$mode-profile"
        if ! test -s "$f.summary.json"; then taskset -c "$cpu" python run.py "$fixture" "$mode" "$f" --profile > "$f.log" 2>&1; fi
    done
done
for round in 1 2 3; do
    if test "$round" = 2; then modes='trial base'; else modes='base trial'; fi
    for fixture in airfoil strip; do for mode in $modes; do
        f="results/$fixture-$mode-$round"
        if ! test -s "$f.summary.json"; then taskset -c "$cpu" python run.py "$fixture" "$mode" "$f" > "$f.log" 2>&1; fi
    done; done
done
