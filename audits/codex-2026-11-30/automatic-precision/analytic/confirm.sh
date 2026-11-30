#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
for c in bracket/dielectric30_1e-3 bracket/pec44_1e-4 supplement/dielectric64_1e-4 bracket/dielectric31_1e-3 supplement/pec56_1e-4; do
 taskset -c "${CPU:-1}" python confirm.py "$1" "${c}_w6_coupled.json"
done
for n in 30 44 64; do
 taskset -c "${CPU:-1}" python oracle.py "$n" 6 2 44
 if [[ $n == 44 ]]; then sh=pec; else sh=dielectric; fi
 taskset -c "${CPU:-1}" python native.py "$1" "$sh" "$n" standard --fixed 4 --degree 3 --out independent-p3
 done
