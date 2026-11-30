#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python_cmd() { if test -n "${PIN:-}"; then taskset -c "$PIN" python "$@"; else python "$@"; fi; }
for tag in equal plain contrast reverse; do
 python_cmd multitrace.py "inputs/junction-$tag.geo" 5 6 5 "results/j-$tag-q6d5"
done
for d in 4 8; do
 python_cmd multitrace.py inputs/square.geo 5.29963200000958 6 "$d" "results/square-d$d"
done
python_cmd multitrace.py inputs/square.geo 5.300161963209581 6 8 results/detuned-square
python_cmd multitrace.py inputs/held.geo 4.347601665727379 5 4 results/exact-noproject --no-projection
python_cmd multitrace.py inputs/twin.geo 5 5 4 results/twin-noproject --no-projection
python_cmd multitrace.py inputs/twin.geo 5 5 4 results/twin-fourwidth --gap-factor 4
python_cmd multitrace.py inputs/held.geo 4.347601665727379 5 4 results/exact-fourwidth --gap-factor 4
