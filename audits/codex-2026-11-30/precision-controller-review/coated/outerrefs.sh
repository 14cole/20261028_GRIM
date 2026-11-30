#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for p in 'nys 9 5 6' 'gal 32 8 3' 'nys 12 7 7' 'gal 46 10 3'; do
 taskset -c "${CPU:-2}" python ref.py "$1" outer7 $p
done
