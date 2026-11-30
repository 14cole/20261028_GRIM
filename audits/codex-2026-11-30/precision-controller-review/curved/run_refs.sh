#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cpu=${CPU:-1}
for s in circle pear; do
 for pars in '5 1 26' '7 1 38' '7 2 42'; do taskset -c "$cpu" python oracle.py "$s" $pars; done
 for n in 5 8 12; do taskset -c "$cpu" python native.py "$1" "$s" reference "$n" 0; done
done
taskset -c "$cpu" python native.py "$1" pear reference 2 0 --mult 4
