#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in 3 15; do
 cases='junction thin gap'
 if [ "$f" = 15 ]; then cases=gap; fi
 for pol in standard tight 1e-3 1e-4; do
    for case in $cases; do
      timeout 110 taskset -c "${CPU:-2}" python solve.py "$checkout" "$case" "$f" "$pol" || echo "runner exit $? $case $f $pol"
    done
 done
done
