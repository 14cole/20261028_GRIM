#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${PYTHON:=python}"
: "${BENCH_CPU:=4}"
for item in 'repeat20 maps r1' 'repeat20 shipping r1' 'repeat20 shipping r2' 'repeat20 maps r2' 'repeat20 maps r3' 'repeat20 shipping r3' 'distinct20 shipping r1' 'distinct20 maps r1'; do
    "$PYTHON" run.py $item --cpu "$BENCH_CPU"
done
