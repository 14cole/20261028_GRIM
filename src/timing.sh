#!/usr/bin/env bash
set -eu
# No dense reference or extra residual products in timed solves.
"$P" -B src/grid.py g400 260,400,grain,1.13,0,1,1,auto 'stock W I' timed 1
"$P" -B src/grid.py g400 260,400,grain,1.13,0,1,1,auto 'I W stock' timed 2
export G="$Q" PYTHONPATH="$Q:$PWD/src"
"$P" -B src/cases.py timed q400 'stock W R I J T P Q' 2
"$P" -B src/cases.py timed c768 'stock W I P Q' 2
"$P" -B src/cases.py timed big 'stock W I P Q R' 1
