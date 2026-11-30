#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for factor in 1.1 1.25 2; do
    for case in junction gap thin; do
        for tol in 1e-3 1e-4; do
            timeout 120 taskset -c "${CPU:-2}" python solve.py "$checkout" "$case" 3 "$tol" --factor "$factor" || echo "runner exit $? $case $tol"
        done
    done
done
for case in junction gap thin; do
   for tol in 1e-3 1e-4; do
       timeout 120 taskset -c "${CPU:-2}" python solve.py "$checkout" "$case" 3 "$tol" --order 2 || echo "runner exit $? $case $tol P2"
   done
done
