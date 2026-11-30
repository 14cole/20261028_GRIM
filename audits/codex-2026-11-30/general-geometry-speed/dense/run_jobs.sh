#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?}" "${PYTHON:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rep in 1 2 3; do
  for case in held near uniq3; do
    case "$rep" in 2) names='unrollv3 shipping';; *) names='shipping unrollv3';; esac
    for var in $names; do
      taskset -c "${BENCH_CPU:-1}" "$PYTHON" job.py "$case" "$var" "$rep"
    done
  done
done
for rep in 1 2 3; do
    case "$rep" in 2) names='unrollv3 shipping';; *) names='shipping unrollv3';; esac
    for case in smoothpec smoothdiel; do
        for var in $names; do
            taskset -c "${BENCH_CPU:-1}" "$PYTHON" job.py "$case" "$var" "$rep"
        done
    done
done
for case in held smoothpec smoothdiel near uniq3; do
    for var in shipping unrollv3; do
        taskset -c "${BENCH_CPU:-1}" "$PYTHON" job.py "$case" "$var" 1 --standard
    done
done
