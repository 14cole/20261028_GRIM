#!/usr/bin/env bash
set -euo pipefail
candidate=$1
evidence=$2
output=$3
mkdir -p "$output"
export GRIM_ROOT="$candidate" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for kernel in native numpy; do
  python "$evidence/pairs.py" run "$evidence/results/fixtures.npz" "$output/candidate_${kernel}_single.npz" "$kernel" single > "$output/${kernel}.log" 2>&1
done
