#!/usr/bin/env bash
set -eu
root=$1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
one(){ taskset -c "${CPU:-4}" python study.py "$root" "$@"; }
for a in 35 85 135; do
 one "$a" 3 raw96 --ref 96 --no-native-grading
 one "$a" 3 raw192 --ref 192 --no-native-grading
 one "$a" 3 ref160 --ref 160
done
for a in 35 85 135; do
 for p in 2 3; do
  one "$a" "$p" plainOff --selection uniform --no-native-grading
  one "$a" "$p" grad45Off --ratio .45 --layers 2 --no-native-grading
  one "$a" "$p" deeper --ratio .3 --layers 4
 done
done
