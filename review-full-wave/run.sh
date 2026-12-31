#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MPLBACKEND=Agg
g++ -O3 -fopenmp -fPIC -shared kernel.cpp -o kernel.so
case "$1" in
  B1) python b1.py && python band.py ;;
  B2) python b2.py && python b2.py B2 ;;
  B3) python b2.py B3 ;;
  A2) python quarter.py && python A2.py --fresh && python counts.py ;;
  roots) python roots.py --fresh ;;
  D2) OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python physical.py && python D2.py ;;
  refs) python refs.py ;;
  *) python "$1.py" ;;
esac
