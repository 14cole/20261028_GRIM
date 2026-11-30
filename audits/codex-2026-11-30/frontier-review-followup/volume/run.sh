#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
: "${PYTHON:=python}"
python controls.py
for tag in held-star held-near held-3 twin; do
  name=held
  case "$tag" in
   held-star) ghz=4.347601665727379;;
   held-near) ghz=4.351949267393106;;
   held-3) ghz=3;;
   twin) ghz=5;name=twin;;
  esac
  for level in '3 4 3' '3 6 5' '4 6 5' '4 8 8' '4 12 10'; do
    set -- $level
    base="results/$tag-p$1-a$2-d$3"
    [ -f "$base.json" ] || "$PYTHON" solve.py "inputs/$name.geo" "$ghz" "$1" "$2" "$3" "$base"
  done
done
