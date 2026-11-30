#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for route in dense compressed; do
    taskset -c "${CPU:-2}" python run.py "$checkout" junction 40 0.22 3 "$route" 0 --diagnostic
done
for scene in gap thin; do
    taskset -c "${CPU:-2}" python run.py "$checkout" "$scene" 40 0.22 3 dense 0
done
