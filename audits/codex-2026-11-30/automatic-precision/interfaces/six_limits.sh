#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
ordinary() { timeout 90 taskset -c "${CPU:-2}" python solve.py "$checkout" "$@" --six-limits; }
for target in 1e-3 1e-4; do
 for scene in junction gap thin; do ordinary "$scene" 3 "$target"; done
done
ordinary gap 3 1e-3 --factor 1.1
ordinary thin 3 1e-3 --factor 1.1
ordinary junction 3 1e-4 --factor 1.1
for ppw in 6 10 14 18 24 28; do
 for scene in gap junction; do
  for target in 1e-3 1e-4; do ordinary "$scene" 3 "$target" --ppw "$ppw"; done
 done
done
