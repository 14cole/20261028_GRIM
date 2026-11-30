#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for spec in 'uniform 140 a' 'graded 128 a' 'graded 128 b' 'uniform 140 b'; do
    read -r route resolution rep <<<"$spec"
    extras=()
    if [[ $route == graded ]]; then extras=(--layers 4 --ratio .18); fi
    timeout -k 2s 150s taskset -c "${CPU:-1}" python case.py "$1" notch "$route" "$resolution" 3 --backend compressed "${extras[@]}" --out "compressed-$rep"
done
