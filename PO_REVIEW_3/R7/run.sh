#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -B geometry.py
python -B collar.py
python -B cuts.py 52 372 1012
python -B subdivide.py
python -B report.py
