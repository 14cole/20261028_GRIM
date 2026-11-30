#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in 32 96 192; do
 for sh in pec dielectric; do
  for target in standard 1e-3 1e-4; do
   timeout -k 3s 110s taskset -c "${CPU:-1}" python native.py "$1" "$sh" "$n" "$target"
  done
 done
done
