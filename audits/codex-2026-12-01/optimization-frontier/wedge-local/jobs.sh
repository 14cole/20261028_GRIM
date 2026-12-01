#!/usr/bin/env bash
set -eu
: "${MAIN:?point to baseline main}"
: "${CAND:?point to the patched export}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
cpu=${TEST_CPU:-1}
for run in 'base 1' 'trial 1' 'trial 2' 'base 2' 'base 3' 'trial 3'; do
 read -r mode rep <<< "$run"
 root=$MAIN
 if test "$mode" = trial; then root=$CAND; fi
 out="results/job-$mode-$rep"
 taskset -c "$cpu" python solve.py "$root" "$out"
done
