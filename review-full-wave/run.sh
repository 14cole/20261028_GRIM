#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MPLBACKEND=Agg
g++ -O3 -fopenmp -fPIC -shared kernel.cpp -o kernel.so
case "$1" in
  B1) python b1.py && python band.py ;;
  B2) python b2.py && python b2.py B2 ;;
  B3) python b2.py B3 ;;
  refs) python refs.py ;;
  *) python "$1.py" ;;
esac
