#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$1; py=${PYTHON:-python}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p holdout
for c in w1 w2 w3 w4; do
    n=$("$py" -c "import sys; from holdout_cases import count; print(count(sys.argv[1]))" "$c")
    "$py" fresh.py run.py --placement confocal "$c" "$n" 0.75 "holdout/$c-mfs.out"
    for size in 128 256 512; do
        "$py" fresh.py shipping.py "$repo" "$c-$size" 2 "holdout/$c-$size.out"
    done
done
