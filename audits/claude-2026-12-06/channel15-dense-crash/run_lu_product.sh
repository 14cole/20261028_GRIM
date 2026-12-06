#!/bin/bash
# Product-level witness for the Dense LU prototype on current main b541b71, on this host made to look like the
# hosted runner: Haswell OpenBLAS kernels and two usable CPUs (GHOST then gives BLAS two threads).
# Stock first (expected: SIGSEGV in the Base-mesh LU), then the overlay from build_lu_overlay.py. One at a time.
# usage: S=<scratch with mainb5 and ov_lu> ./run_lu_product.sh
A=$(cd "$(dirname "$0")" && pwd)
ulimit -c 0
for v in mainb5 ov_lu; do
  mkdir -p $S/ch15/t2_$v && cd $S/ch15/t2_$v && \
  OPENBLAS_CORETYPE=Haswell taskset -c 0,1 python $A/launch.py $S/ch15/t2_$v/dense python $A/inner.py $S/$v $A/results/case.geo 15 $S/ch15/t2_$v/dense --budget 13 --mode dense --dump-every 0
done
