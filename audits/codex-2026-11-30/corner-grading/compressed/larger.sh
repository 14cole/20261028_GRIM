#!/bin/bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cpu=${CPU:-3}; repo=${1:?repository path}
python second.py
for job in 'larger_uniform 1' 'larger_quarter 1' 'larger_quarter 2' 'larger_uniform 2'; do
 read -r f rep <<< "$job"
 if [ ! -s "raw/$f-compressed-p2-$rep/record.json" ];then taskset -c "$cpu" python measure.py "$repo" "$f" compressed 2 "$rep";fi
done
