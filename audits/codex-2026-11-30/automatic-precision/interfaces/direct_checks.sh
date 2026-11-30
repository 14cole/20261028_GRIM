#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for spec in 'gap 1e-3' 'junction 1e-4'; do
 read -r scene target <<< "$spec"
 timeout 90 taskset -c "${CPU:-2}" python solve.py "$checkout" "$scene" 3 "$target" --factor 1.1 --six-limits --unobserved
done
for ppw in 18 28; do
 timeout 90 taskset -c "${CPU:-2}" python solve.py "$checkout" gap 3 1e-3 --ppw "$ppw" --six-limits --unobserved
done
for spec in 'junction 1e-4 22' 'thin 1e-3 16'; do
 read -r scene tol ppw <<< "$spec"
 timeout 90 taskset -c "${CPU:-2}" python solve.py "$checkout" "$scene" 3 "$tol" --ppw "$ppw" --six-limits --unobserved
done
