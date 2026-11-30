#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
run() {
    timeout 150 taskset -c "${CPU:-2}" python run.py "$checkout" "$@" || echo "runner exit $? $*"
}
for scene in junction thin gap; do run "$scene" 80 1 3 dense 0; done
for scene in gap thin; do run "$scene" 80 1 2 dense 0; done
# Actual hierarchical operator at this size, unlike the direct small tiles.
for scene in gap thin junction; do
 for ratio in 1 0.22; do run "$scene" 40 "$ratio" 3 compressed 0; done
done
# Repeat the fixed small-count timing cases in reverse ratio order.
for scene in gap thin junction; do
 for ratio in 0.22 0.5 1; do run "$scene" 12 "$ratio" 3 dense 1; done
done
