#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
r=${GHOST_ROOT:-/workspace/ghost-ram-release/candidate}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for k in mixed wedge mixed2; do
 for s in initial accepted; do
   python interventions.py "$k" "$s"
   for mode in frozen first; do
    x=$k-$s-$mode
    python bounded.py interventions/$x taskset -c "${CPU:-4}" python trace.py "$r" interventions/$x.geo interventions/$x --freq 15 --fixed-p 3 --coarse 8
   done
 done
done
