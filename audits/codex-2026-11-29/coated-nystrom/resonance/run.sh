#!/usr/bin/env bash
set -eu
checkout=${1:?Pass the root of the GHOST source checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
for d in 1 2 3 4; do python scan.py vacuum core "$d"; done
for mat in vacuum lossless; do python scan.py "$mat" core 4 --ratios .9999 1.0001; done
for mat in lossless lossy; do python scan.py "$mat" core 4; done
for mat in vacuum lossless lossy; do python scan.py "$mat" outer 4; done
for n in 24 48 96; do python circle_control.py "$n"; done
for n in 32 64; do python reference.py "$checkout" vacuum core "$n"; done
python reference.py "$checkout" vacuum outer 64
for mat in lossless lossy; do python reference.py "$checkout" "$mat" core 24; done
python reference.py "$checkout" vacuum core 96 --ratios .9999 1 1.0001
python reference.py "$checkout" lossless core 48 --ratios .9999 1 1.0001
for mat in lossless lossy; do
    python reference.py "$checkout" "$mat" outer 24
    python reference.py "$checkout" "$mat" outer 48 --ratios 1
done
python summarize.py
