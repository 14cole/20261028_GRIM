#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for row in 'one 16 uniform16' 'corners1 16 graded16' 'one 22 uniform22' 'one 32 uniform32' 'corners1 32 graded32' 'ref1 80 ref80' 'ref2 144 ref144'; do
    read -r mode n tag <<<"$row"
    taskset -c "${CPU:-4}" python trial.py "$1" "$mode" "high/$tag" --ghz 15 --division "$n" --degree 3
done
