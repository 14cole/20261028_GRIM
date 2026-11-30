#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${PYTHON:=python}"
: "${BENCH_CPU:=4}"
for i in 1 2 3; do "$PYTHON" run.py repeat20 maps6 "r$i" --cpu "$BENCH_CPU"; done
"$PYTHON" run.py distinct20 maps6 r1 --cpu "$BENCH_CPU"
