#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for sh in notch sheet; do
  for rep in a b; do
    choices='uniform graded'
    if [[ $rep == b ]]; then choices='graded uniform'; fi
    for route in $choices; do
        if [[ $route == uniform ]]; then size=64; extras=(); else size=6; extras=(--layers 2 --ratio .35); fi
        taskset -c "${CPU:-1}" python case.py "$1" "$sh" "$route" "$size" 3 "${extras[@]}" --out "matched-$rep"
    done
  done
done
