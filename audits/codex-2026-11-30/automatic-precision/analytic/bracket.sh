#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for n in 29 30 31 44; do
 if [[ $n != 44 ]]; then sh=dielectric; limit=1e-3; else sh=pec; limit=1e-4; fi
 taskset -c "${CPU:-1}" python native.py "$1" "$sh" "$n" "$limit" --ppw 6 --coupled --out bracket
 for spec in '6 0 30' '5 1 36'; do read -r p d q <<< "$spec"; taskset -c "${CPU:-1}" python oracle.py "$n" "$p" "$d" "$q"; done
 done
