#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
out=${1:?new output directory}
mkdir "$out"
for case in asymmetric near_gap; do
  for ppw in 18 36 72; do
    for model in stair fitted; do
      for shift in 0 0.43; do
        python run.py "$case" "$ppw" "$model" "$out/${case}-${ppw}-${model}-${shift}" --shift "$shift"
      done
    done
  done
done
for model in fitted stair; do
  python run.py transparent 36 "$model" "$out/zero-${model}"
done
for case in asymmetric near_gap; do
  python run.py "$case" 72 fitted "$out/${case}-pml" --pad 0.8 --absorber 0.9
  python run.py "$case" 108 fitted "$out/${case}-108" --shift 0.43
done
