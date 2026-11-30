#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST checkout}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for row in 'gap 1e-3 18' 'gap 1e-3 28' 'junction 1e-4 22' 'junction 1e-4 23' 'thin 1e-3 16' 'thin 1e-3 17' 'thin 1e-3 18'; do
 read -r scene target ppw <<< "$row"
 timeout 90 taskset -c "${CPU:-2}" python solve.py "$checkout" "$scene" 3 "$target" --ppw "$ppw" --six-limits --order 2
done
