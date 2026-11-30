#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for n in 24 40; do
 for ratio in 1 0.5 0.22; do
    taskset -c "${CPU:-2}" python run.py "$checkout" gap "$n" "$ratio" 3 dense 0 --ghz 15
 done
done
for pair in '48 3' '80 2' '80 3' '112 3'; do
 read -r n p <<< "$pair"
 taskset -c "${CPU:-2}" python run.py "$checkout" gap "$n" 1 "$p" dense 0 --ghz 15
done
