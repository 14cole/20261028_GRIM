#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p results
cpu="${BENCH_CPU:-1}"
for spec in "none 0" "dense 0" "hidden 1e-7" "sampled 1e-7" "hidden 1e-3" "sampled 1e-3" "hidden 1" "sampled 1" "hidden 20" "sampled 20"; do
    read -r mode gain <<< "$spec"
    tag="results/$mode-$gain"
    taskset -c "$cpu" "${PYTHON:-python}" job.py "$mode" "$gain" "$tag" >"$tag.log" 2>&1
done
for n in 32 56;do
    tag="results/reference-$n"
    taskset -c "$cpu" "${PYTHON:-python}" job.py dense 0 "$tag" --p 3 --panels-per-side "$n" >"$tag.log" 2>&1
done
for mode in sampled hidden;do
    for n in 10 10000;do
        tag="results/list-$mode-$n"
        taskset -c "$cpu" "${PYTHON:-python}" job.py "$mode" "$n" "$tag" --list-units >"$tag.log" 2>&1
    done
done
