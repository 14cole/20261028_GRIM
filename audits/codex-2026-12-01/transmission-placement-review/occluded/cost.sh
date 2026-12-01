#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?}" "${PYTHON:=python}" "${BENCH_CPU:=2}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for spec in 'multi 6 6' 'ghost 3 5'; do
    set -- $spec
    for rep in 1 2; do
        if [ "$rep" -eq 1 ]; then both='exact visible'; else both='visible exact'; fi
        for method in $both; do
            o="results/blocked-$1-$method-$2-$3-rep$rep"
            taskset -c "$BENCH_CPU" "$PYTHON" job.py blocked "$1" "$method" "$2" "$3" --rep "$rep" >"$o.log" 2>&1
        done
    done
done
