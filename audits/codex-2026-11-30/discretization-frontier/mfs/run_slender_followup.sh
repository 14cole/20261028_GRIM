#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-python}
for n in 96 144 192 240; do
    for off in 0.55 0.85; do
        end="results/slender15_confocal_${n}_${off}.field"
        if test -e "${end%.field}.json"; then continue; fi
        "$py" fresh.py run.py --placement confocal slender15 "$n" "$off" "$end"
    done
done
