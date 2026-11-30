#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for c in core outer7; do
 ns='14 30'; [ "$c" = outer7 ] && ns='30 40'
 for n in $ns; do
  for m in 1 .8; do
   taskset -c "${CPU:-2}" python trial.py "$1" "$c" 1 .0001 --margin "$m" --graded "$n"
  done
 done
done
for p in 'core -12 .001' 'core -20 .0001' 'outer7 -12 .001' 'outer7 36 .0001'; do
  timeout 45 taskset -c "${CPU:-2}" python trial.py "$2" $p --baseline || printf 'bounded 45s: %s\n' "$p"
done
