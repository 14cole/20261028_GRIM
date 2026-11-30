#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in 32 96 192; do
 for spec in '4 0 22' '6 0 30' '5 1 36'; do
  read -r p d q <<<"$spec"; taskset -c "${CPU:-1}" python oracle.py "$n" "$p" "$d" "$q"
 done
done
