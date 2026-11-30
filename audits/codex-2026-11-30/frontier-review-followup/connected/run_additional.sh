#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
run() { if test -n "${PIN:-}"; then taskset -c "$PIN" python multitrace.py "$@"; else python multitrace.py "$@"; fi; }
for spec in '4.347601665727379 5 4 exact' '4.351949267393106 5 4 near' '3 5 4 three' '4.347601665727379 6 6 exact'; do
 set -- $spec
 run inputs/held.geo "$1" "$2" "$3" "results/direct-$4-q$2d$3" --direct
done
for spec in 'twin 5' 'held 4.347601665727379'; do
 set -- $spec
 run "inputs/$1.geo" "$2" 6 6 "results/fourwidth-$1-q6d6" --gap-factor 4
done
run inputs/held.geo 4.347601666 4 2 results/star-q4d2
