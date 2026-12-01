#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?}" "${PYTHON:=python}" "${BENCH_CPU:=2}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for f in blocked open; do
  for m in exact visible single none; do
    for spec in 'ghost 3 5' 'multi 6 6'; do
      set -- $spec
      o="results/$f-$1-$m-$2-$3"
      if [ ! -f "$o.json" ]; then taskset -c "$BENCH_CPU" "$PYTHON" job.py "$f" "$1" "$m" "$2" "$3" >"$o.log" 2>&1; fi
    done
  done
done
