#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${GRIM_ROOT:?export of production main at 394f782}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PY=${PYTHON:-python}
"$PY" run.py
"$PY" job.py mixed cross audit-mixed audit-only
"$PY" job.py foil cross audit-foil audit-only
"$PY" score.py
