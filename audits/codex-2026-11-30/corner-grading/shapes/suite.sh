#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
base=$1
cd "$(dirname "$0")"
run(){ timeout -k 2s 30s taskset -c "${CPU:-1}" python case.py "$base" "$@" || echo "external-limit $*" ; }
run openpec uniform 6 2
run openpec graded 6 3 --layers 2 --ratio .35
for sh in sheet notch circle; do
  for p in 2 3 1; do
    run "$sh" uniform 6 "$p"
    run "$sh" graded 6 "$p" --layers 2 --ratio .35
    if [[ $sh != circle ]]; then run "$sh" graded 6 "$p" --layers 4 --ratio .18; fi
  done
  run "$sh" auto 0 1
done
for p in 2 3; do run circle all 6 "$p" --layers 2 --ratio .35; done
for spec in 'notch 16 2' 'sheet 64 2' 'circle 2 2' 'notch 32 3' 'sheet 128 3' 'circle 4 3' 'notch 64 3' 'sheet 256 3' 'circle 8 3' 'notch 64 2' 'sheet 256 2' 'circle 8 2' 'notch 64 1' 'sheet 256 1' 'circle 8 1'; do
 read -r sh n p <<<"$spec"
 run "$sh" ref "$n" "$p"
done
