#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for geo in held airfoil; do
    n=0
    for rows in 64 8 8 64; do
        n=$((n+1))
        taskset -c "${BENCH_CPU:-2}" "${PYTHON:-python}" run.py "$1" "$geo" "$rows" "results/$geo-$n-$rows"
    done
    for rows in 64 8; do
        taskset -c "${BENCH_CPU:-2}" "${PYTHON:-python}" run.py "$1" "$geo" "$rows" "results/$geo-trace-$rows" --trace
    done
done
