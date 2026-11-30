#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
out=${1:?new output directory}
mkdir "$out"
python run.py 2.5 36 "$out/asymmetric-control" --coated-control --shift 0.43
for spec in '5 24' '5 48' '5 96' '15 24' '15 48' '15 96' '5 144'; do
   set -- $spec
   python run.py "$1" "$2" "$out/$1-$2"
done
python run.py 5 96 "$out/5-96-shift" --shift 0.70
