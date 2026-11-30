#!/bin/sh
set -eu
cd "$(dirname "$0")"
repo=$1
mkdir -p shipping
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-python}
"$py" fresh.py shipping.py "$repo" polygon 0 shipping/polygon-auto.out
for n in 64 128 256 512; do
   "$py" fresh.py shipping.py "$repo" "ellipse-$n" 2 "shipping/ellipse-$n-p2.out"
done
"$py" fresh.py shipping.py "$repo" ellipse-128 3 shipping/ellipse-128-p3.out
"$py" fresh.py shipping.py "$repo" ellipse-128 0 shipping/ellipse-128-auto.out
for shape in ellipse ellipse-64 ellipse-128; do
    for n in 32 64 96; do
        for o in 0.12 0.30; do
            "$py" fresh.py run.py "$shape" "$n" "$o" "results/${shape}_${n}_${o}.field"
        done
    done
done
