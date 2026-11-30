#!/bin/bash
set -eu
cd "$(dirname "$0")"
repo=${1:?GHOST main checkout}
cpu=${CPU:-3}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
taskset -c "$cpu" python same_count.py "$repo"
for args in 'uniform_match 1' 'uniform_match 2' 'uniform 9 --diagnose' 'half 9 --diagnose' 'quarter 9 --diagnose' 'uniform_match 9 --diagnose'; do
    read -r case_name rep diagnose <<< "$args"
    if [ ! -s "raw/$case_name-compressed-p2-$rep/record.json" ]; then
        taskset -c "$cpu" python measure.py "$repo" "$case_name" compressed 2 "$rep" $diagnose
    fi
done
