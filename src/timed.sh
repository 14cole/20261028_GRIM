#!/usr/bin/env bash
set -eu
export G="$1" PYTHONPATH="$1:$PWD/src" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
shift
test ! -e "raw/$2.json"
date -u
"$P" -B src/material.py "$@"
date -u
