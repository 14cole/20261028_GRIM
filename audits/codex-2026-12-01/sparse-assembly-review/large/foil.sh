#!/bin/bash
set -eu
cd "$(dirname "$0")"
export STOCK_AIRFOIL=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for row in 'foil-base 1e-12 1e-11' 'foil-mid 3e-12 1e-11' 'foil-loose 1e-10 1e-9'; do
  read -r tag tol gate <<< "$row"
  "$PYTHON" "$SPARSE/tree.py" "results/$tag.tree.json" "$PYTHON" job.py "$tag" "$tol" "$gate" > "results/$tag.log" 2>&1
done
DENSE_CONTROL=1 "$PYTHON" "$SPARSE/tree.py" results/foil-dense.tree.json "$PYTHON" job.py foil-dense 1e-12 1e-11 > results/foil-dense.log 2>&1
for row in '3e-12 1e-11 foil-audit-mid' '1e-10 1e-9 foil-audit-loose'; do
  read -r tol gate tag <<< "$row"
  "$PYTHON" audit.py "$tol" "$gate" "$tag" > "results/$tag.log" 2>&1
done
