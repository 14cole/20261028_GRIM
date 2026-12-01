#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for row in '3e-12 1e-11 audit-mid' '1e-10 1e-9 audit-loose'; do
 read -r tol gate tag <<< "$row"
 [[ -f "results/$tag.json" ]] || "$PYTHON" audit.py "$tol" "$gate" "$tag" > "results/$tag.log" 2>&1
done
