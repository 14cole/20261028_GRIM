#!/usr/bin/env bash
set -eu
checkout="${1:?Absolute GHOST checkout}"
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run() {
    timeout 110 taskset -c "${CPU:-2}" python run.py "$checkout" "$@" || echo "runner exit $? $*"
}
for scene in junction thin gap; do run "$scene" 6 1 3 dense 0; done
for scene in junction thin gap; do
    for ratio in 0.5 0.22; do run "$scene" 6 "$ratio" 3 dense 0; done
    run "$scene" 12 1 3 dense 0
    for ratio in 0.5 0.22; do run "$scene" 12 "$ratio" 3 dense 0; done
done
for n in 24 48; do
    for scene in junction thin gap; do run "$scene" "$n" 1 3 dense 0; done
done
for scene in junction thin gap; do run "$scene" 48 1 2 dense 0; done
for scene in junction thin gap; do
    for ratio in 1 0.5 0.22; do run "$scene" 12 "$ratio" 3 compressed 0; done
done
