#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
r=${GHOST_ROOT:-/workspace/ghost-ram-release/candidate}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for name in wedge mixed mixed2; do for layer in 0 4 8; do
 x=$name-L$layer
 taskset -c "${CPU:-4}" python preflight.py "$r" claude-fixtures/$x.geo preflight/$x.json
done; done
for layer in 0 2 4; do
 taskset -c "${CPU:-4}" python preflight.py "$r" own-fixtures/kite-L$layer.geo preflight/own-L$layer.json --freq 6
done
for layer in 0 12; do
 taskset -c "${CPU:-4}" python preflight.py "$r" claude-fixtures/mixed-L$layer.geo preflight/small-L$layer.json --freq 2.5
 taskset -c "${CPU:-4}" python trace.py "$r" claude-fixtures/mixed-L$layer.geo traced/small-mixed-L$layer --gate precise --freq 2.5
done
