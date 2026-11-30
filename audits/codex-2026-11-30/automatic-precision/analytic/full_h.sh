#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for spec in 'dielectric 30 1e-3' 'pec 44 1e-4' 'dielectric 64 1e-4' 'dielectric 31 1e-3' 'pec 56 1e-4'; do
 read -r sh n limit <<<"$spec"
 taskset -c "${CPU:-1}" python native.py "$1" "$sh" "$n" "$limit" --ppw 6 --coupled --factor 2 --out full_h
 done
