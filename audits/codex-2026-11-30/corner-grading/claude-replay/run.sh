#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for cfg in '2.5 1 .17 fork' '2.5 2 .17 fork' '2.5 1 .17 spawn' '15 1 .17 spawn' '15 2 .17 spawn'; do
    read -r f p q method <<<"$cfg"
    taskset -c "${CPUS:-0,1}" python replay.py "$1" "$2" "$f" "$p" "$q" results --method "$method" --wall 14 --rss 450
done
