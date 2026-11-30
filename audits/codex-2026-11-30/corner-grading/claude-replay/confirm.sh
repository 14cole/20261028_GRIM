#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for row in '2.5 2 fork baseline' '2.5 1 fork proposed' '15 2 spawn baseline' '15 1 spawn proposed'; do
    read -r ghz p method variant <<<"$row"
    tree=$2
    if [[ $variant == proposed ]]; then tree=$3; fi
    taskset -c "${CPUS:-3,4}" python replay.py "$1" "$tree" "$ghz" "$p" .17 "$variant" --method "$method" --wall 130 --rss 1024
done
