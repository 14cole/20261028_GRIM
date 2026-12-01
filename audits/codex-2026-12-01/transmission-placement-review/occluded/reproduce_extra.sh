#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?}" "${PYTHON:=python}" "${FEM_PYTHON:=python}" "${BENCH_CPU:=2}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
"$PYTHON" fixtures.py
for shape in blocked open; do
    for mode in exact single visible none; do taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" mesh "$mode" 2 6; done
    for level in '12 9' '18 11' '28 13' '36 13'; do
        set -- $level
        if [ "$1" -ge 28 ]; then extra='--radius-factor 1.08 --extra-modes 19'; else extra=''; fi
        taskset -c "$BENCH_CPU" "$FEM_PYTHON" solve.py "inputs/$shape.geo" 6 4 "$1" "$2" "results/$shape-fem-$1-$2" $extra
    done
    taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" ghost exact 8 11
done
"$PYTHON" score.py
for shape in blocked open; do
    taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" guard exact 6 6
    taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" auto none 3 5
    taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" multi exact 8 10
done
"$PYTHON" score.py
for shape in blocked open; do
    taskset -c "$BENCH_CPU" "$PYTHON" job.py "$shape" strict none 2 6
done
for density in 18 20 22 24; do
    taskset -c "$BENCH_CPU" "$PYTHON" direct_strict.py blocked "$density"
done
taskset -c "$BENCH_CPU" "$PYTHON" direct_strict.py open 20
"$PYTHON" score.py
