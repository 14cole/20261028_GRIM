#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p volume_results
for spec in "9 8" "14 11";do
  read -r ppw depth <<< "$spec"
  tag="volume_results/p4-$ppw"
  taskset -c "${BENCH_CPU:-1}" "${FEM_PYTHON:-python}" volume_source/solve.py fault.geo 7.1 4 "$ppw" "$depth" "$tag" --max-dofs 165000 >"$tag.log" 2>&1
done
