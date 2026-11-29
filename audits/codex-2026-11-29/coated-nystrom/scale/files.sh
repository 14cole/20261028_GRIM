#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST source checkout}
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rep in 3 4; do
    choices='1e-3 dense compressed 1e-4'
    if [[ $rep == 4 ]]; then choices='1e-4 compressed dense 1e-3'; fi
    for route in $choices; do
        if [[ $route == dense || $route == compressed ]]; then
            taskset -c "${CPU:-3}" python ../shipping/run.py "$checkout" asymmetric "$route" 180 "$rep" --fixtures inputs --output runs
        else
            taskset -c "${CPU:-3}" python ../adaptive/native_io.py "$checkout" inputs/asymmetric_auto.geo "runs/file-$route-r$rep" --frequency-ghz 15 --target "$route" --reference-fixture inputs/asymmetric.json --reference-run "runs/candidate-$route"
        fi
    done
done
