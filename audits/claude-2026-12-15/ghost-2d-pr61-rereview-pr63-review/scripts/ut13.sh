#!/bin/bash
# usage: ut13.sh <worktree> <label> [ENV=VAL ...]
R=$(cd "$(dirname "$0")/.." && pwd)
wt=$1; lab=$2; shift 2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for kv in "$@"; do export "$kv"; done
cd $R/t/$wt/tools/GHOST && python -m unittest discover -s tests -v > $R/out/ut/$lab.log 2>&1
echo "$lab exit $?" >> $R/out/ut/done.txt
