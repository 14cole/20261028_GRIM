#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in 28 32 40 56 64; do
 for sh in dielectric pec; do
  for limit in 1e-3 1e-4; do
    taskset -c "${CPU:-1}" python native.py "$1" "$sh" "$n" "$limit" --ppw 6 --coupled --out supplement
  done
 done
 for spec in '6 0 30' '5 1 36' ; do
  read -r p d q <<< "$spec"
  if [[ "$n" != 32 ]]; then taskset -c "${CPU:-1}" python oracle.py "$n" "$p" "$d" "$q"; fi
 done
 done
