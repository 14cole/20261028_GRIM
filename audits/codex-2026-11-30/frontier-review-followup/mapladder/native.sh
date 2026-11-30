#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-python}
for spec in 'near 5' 'cluster7 10' 'rep3 5' 'uniq3 5' 'mix5 5' 'cluster7 5'; do
 "$py" native.py "$1" "$2" $spec 6 7
 "$py" native.py "$1" "$2" $spec 10 10
done
