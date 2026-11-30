#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
r=${GHOST_ROOT:-/workspace/ghost-ram-release/candidate}
python own.py
for gate in standard precise; do for l in 0 2 4; do
 taskset -c "${CPU:-4}" python trace.py "$r" own-fixtures/kite-L$l.geo own-runs/$gate-L$l --freq 6 --gate "$gate"
done; done
