#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for s in 'circle ref 4 2' 'sheet graded 6 3 --layers 2 --ratio .35' 'sheet graded 6 3 --layers 4 --ratio .18' 'notch graded 6 3 --layers 4 --ratio .18' 'sheet ref 256 3' 'notch ref 64 3'; do
 read -ra args <<<"$s"
 timeout -k 2s 90s taskset -c "${CPU:-1}" python case.py "$1" "${args[@]}" --q 24
done
