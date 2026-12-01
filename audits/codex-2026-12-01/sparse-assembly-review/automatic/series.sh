#!/bin/bash
set -eu
cd "$(dirname "$0")"
export GRIM_ROOT="${GRIM_ROOT:?export of main at 394f782 required}"
export NESTED_G_ANC=256 NESTED_DELTA=0.05 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for mode in shipping nested dense; do
  args=()
  if [[ $mode != dense ]]; then args=(audit); fi
  "$PYTHON" run.py "$mode" "$mode" "${args[@]}" > "results/$mode.log" 2>&1
done
