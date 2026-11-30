#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
src=$1
raw_dir=${2:-raw}
py=${PYTHON:-python}
core=${BENCH_CPU:-2}
mkdir -p "$raw_dir" results
for geom in airfoil bean two_shells; do
  taskset -c "$core" "$py" capture.py "$src" "$geom" --raw "$raw_dir"
  for ref in results/"$geom"-*-manifest.json; do taskset -c "$core" "$py" analyze.py "$raw_dir" "$ref"; done
  taskset -c "$core" "$py" apply.py "$raw_dir" "$geom-0"
done
