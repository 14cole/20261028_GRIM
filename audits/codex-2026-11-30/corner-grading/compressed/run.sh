#!/bin/bash
set -eu
cd "$(dirname "$0")"
repo=${1:?GHOST main checkout}
cpu=${CPU:-3}
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 
for job in 'uniform compressed 2 1' 'half compressed 2 1' 'quarter compressed 2 1' 'quarter compressed 2 2' 'half compressed 2 2' 'uniform compressed 2 2' 'uniform dense 2 1' 'quarter dense 2 1' 'ref40 dense 3 1' 'ref64 dense 3 1' 'ref88 dense 3 1'; do
    read -r f method p rep <<<"$job"
    if [ ! -f "raw/$f-$method-p$p-$rep/record.json" ]; then
        taskset -c "$cpu" python measure.py "$repo" "$f" "$method" "$p" "$rep"
    fi
done
