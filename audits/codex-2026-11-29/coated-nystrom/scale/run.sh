#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST source checkout}
cpu=${CPU:-1}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")"
python prepare.py
mkdir -p runs
for spec in 1e-3 1e-4; do
    taskset -c "$cpu" python ../adaptive/adaptive_run.py inputs/asymmetric.json "runs/candidate-$spec" --target "$spec" --angles 180 --max-unknowns 2304
done
for spec in '32 1' '32 2' '64 1' '64 2'; do
    read -r sub order <<< "$spec"
    taskset -c "$cpu" python ../reference/run_reference.py "$checkout" inputs runs asymmetric "$sub" --order "$order"
done
for r in 1 2; do
    methods='dense compressed'
    if [[ "$r" == 2 ]]; then methods='compressed dense'; fi
    for method in $methods; do
        taskset -c "$cpu" python ../shipping/run.py "$checkout" asymmetric "$method" 180 "$r" --fixtures inputs --output runs
    done
done
