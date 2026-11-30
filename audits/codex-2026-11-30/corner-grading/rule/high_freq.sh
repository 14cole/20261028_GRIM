#!/usr/bin/env bash
set -eu
root=$1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
one(){ taskset -c "${CPU:-4}" python study.py "$root" 85 "$@" --freq 15; }
one 3 ref96 --ref 96
one 3 ref160 --ref 160
one 2 ref160 --ref 160
for p in 2 3; do
 one "$p" plain --selection uniform
 one "$p" equal2 --selection equal --layers 2
 one "$p" grad45 --ratio .45 --layers 2
 one "$p" grad25 --ratio .25 --layers 2
 one "$p" grad45l3 --ratio .45 --layers 3
done
