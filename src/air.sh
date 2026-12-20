#!/usr/bin/env bash
# 'both main' starts the first airfoil pair. 'native' completes the reversed
# high-budget control group before the final three airfoil sweeps.
# Use 'single ARM' for a targeted airfoil reproduction.
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
if [ "$*" = native ];then
    for arm in main2 native2 schedule2 both2;do bash src/materials.sh generous "$arm";done
    set -- main2 both2 native
elif [ "$1" = single ];then
    shift
fi
for arm in "$@";do
  case "$arm" in
    main|main2) g=$BASE;;
    both) g=$Q;;
    both2) g=$B;;
    native) g=$L;;
    *) exit 2;;
  esac
  test ! -e "raw/air-$arm.json"
  date -u
  G="$g" PYTHONPATH="$g:$PWD/src" "$P" -B src/run.py foil "air-$arm" 1,2,3,4,5,6,7,8,9,10 13.68 auto 4
  date -u
done
