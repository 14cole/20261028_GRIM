#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?point to GHOST at 394f782}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-python}
cpu=${BENCH_CPU:-2}
mkdir -p results
"$py" fixture.py
taskset -c "$cpu" "$py" campaign.py
taskset -c "$cpu" "$py" extra.py
taskset -c "$cpu" "$py" balanced.py
taskset -c "$cpu" "$py" job.py witness fixed 1e-11 1e-11 48 --audit
"$py" score.py
