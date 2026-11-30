#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cpu=${CPU:-1}
for pars in '5 0 26' '6 0 32' '6 1 36'; do taskset -c "$cpu" python oracle.py smooth $pars; done
for n in 2 4; do taskset -c "$cpu" python native.py "$1" smooth reference "$n" 0; done
for factor in 1 .8; do python sweep.py "$1" "$2" --route research --cpu "$cpu" --smooth-only --margin "$factor"; done
python sweep.py "$1" "$2" --route stock --smooth-only --cpu "$cpu"
python score.py
