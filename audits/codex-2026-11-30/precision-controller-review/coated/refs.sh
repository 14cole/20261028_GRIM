#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for c in core minus plus; do
 for param in 'gal 14 8 3' 'gal 20 10 3' 'nys 5 5 6' 'nys 7 7 6'; do
  taskset -c "${CPU:-2}" python ref.py "$1" "$c" $param
 done
done
