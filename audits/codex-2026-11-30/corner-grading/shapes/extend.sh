#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
base=$1
run(){ timeout -k 2s 120s taskset -c "${CPU:-1}" python case.py "$base" "$@" || echo "external-limit $*"; }
run notch notchtip 6 3 --layers 2 --ratio .35
run notch outertips 6 3 --layers 2 --ratio .35
run notch notchtip 6 3 --layers 4 --ratio .18
run notch outertips 6 3 --layers 4 --ratio .18
run sheet ref 512 3
run notch ref 128 3
run sheet ref 1024 3
run notch ref 128 2
run sheet ref 1024 2
run notch ref 192 3
