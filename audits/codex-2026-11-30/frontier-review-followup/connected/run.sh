#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
run() {
  if test -s "results/$5.npz"; then return; fi
  if test -n "${PIN:-}"; then
     taskset -c "$PIN" python multitrace.py "$1" "$2" "$3" "$4" "results/$5" ${6:-}
  else
     python multitrace.py "$1" "$2" "$3" "$4" "results/$5" ${6:-}
  fi
}
for l in '4 2' '5 4' '6 6' '8 8'; do
  set -- $l
  run inputs/held.geo 4.347601665727379 "$1" "$2" "exact-q$1d$2"
  run inputs/twin.geo 5 "$1" "$2" "twin-q$1d$2"
done
for l in '4 2' '6 6'; do
  set -- $l
  run inputs/held.geo 3 "$1" "$2" "three-q$1d$2"
  run inputs/held.geo 4.351949267393106 "$1" "$2" "near-q$1d$2"
done
