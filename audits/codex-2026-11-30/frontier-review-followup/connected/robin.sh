#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
run() { if test -n "${PIN:-}"; then taskset -c "$PIN" python multitrace.py "$@"; else python multitrace.py "$@"; fi; }
for spec in 'square 5.2996320000096 4 2' 'square 5.2996320000096 6 5' 'square 5.2996320000096 8 7' 'held 4.347601665727379 5 4' 'twin 5 5 4' 'held 4.347601665727379 6 6' 'twin 5 6 6'; do
 set -- $spec
 run "inputs/$1.geo" "$2" "$3" "$4" "results/robin-$1-q$3d$4" --pec-robin
done
