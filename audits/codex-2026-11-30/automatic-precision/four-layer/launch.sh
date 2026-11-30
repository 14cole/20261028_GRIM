#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
r=${GHOST_ROOT:-/workspace/ghost-ram-release/candidate}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
run () { taskset -c "${CPU:-4}" python trace.py "$r" "$@"; }
for k in wedge mixed mixed2; do for l in 0 4 8; do run claude-fixtures/$k-L$l.geo traced/$k-L$l --gate standard --freq 15; done; done
