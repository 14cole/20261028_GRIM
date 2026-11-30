#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for freq in 2.55 2.8 3.2 3.45; do
  for pair in 'junction 1e-4' 'thin 1e-3'; do
   read -r scene tol <<< "$pair"
   timeout 120 taskset -c "${CPU:-2}" python solve.py "$checkout" "$scene" "$freq" "$tol" || echo "runner exit $? $scene $freq $tol"
   python check_scan.py "$checkout" "$scene" "$freq" "$tol"
  done
done
