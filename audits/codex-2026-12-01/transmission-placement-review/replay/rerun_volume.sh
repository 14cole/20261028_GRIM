#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${VOLUME:?path to volume study with solve.py and dependencies}" 
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p guard_fields
for off in 0 0.001;do
  freq=$(python -c 'from core_fixture import core_mode_ghz;import sys;print(core_mode_ghz*(1+float(sys.argv[1])))' "$off")
  python "$VOLUME/solve.py" core.geo "$freq" 4 11 9 "guard_fields/${off}_volume"
done
