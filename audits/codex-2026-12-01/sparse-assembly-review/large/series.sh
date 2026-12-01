#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for item in 'base1 1e-12 1e-11' 'mid1 3e-12 1e-11' 'loose1 1e-10 1e-9' 'mid2 3e-12 1e-11' 'base2 1e-12 1e-11'; do
 read -r name tol gate <<< "$item"
 [ -f "results/$name.tree.json" ] || "$PYTHON" "$SPARSE/tree.py" "results/$name.tree.json" "$PYTHON" job.py "$name" "$tol" "$gate" > "results/$name.log" 2>&1
done
