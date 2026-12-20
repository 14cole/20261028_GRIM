#!/usr/bin/env bash
set -eu
"$P" -B src/grid.py g400 260,400,grain,1.13,0,1,1,auto 'dense stock W R I J T'
export G="$Q" PYTHONPATH="$Q:$PWD/src"
"$P" -B src/cases.py audit q400 'dense stock W R I J T' 1
"$P" -B src/cases.py audit 'q100 tiny c256 rhs s7 s33 petal tilt warm dual degree2' 'dense stock W I' 3
"$P" -B src/cases.py audit 'c512 c768 fine' 'dense stock W I' 3
"$P" -B src/cases.py audit multi 'dense stock W I' 1
"$P" -B src/cases.py audit 's1 s3' 'dense W I' 2
"$P" -B src/cases.py audit big 'dense stock W I' 1
