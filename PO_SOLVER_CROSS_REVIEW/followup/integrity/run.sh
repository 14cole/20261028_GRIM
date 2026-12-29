#!/bin/bash
set -euo pipefail
root=$(git -C "$1" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = 91c53fe8c1774ec8b623cfed70f16566618f332d
export PYTHONPATH="$root:$root/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
python -u check.py >check.log
python -u control.py >control.log
python -u diagcheck.py >diagcheck.log
python -u experiments.py raw rocket,four >raw.log
python -u experiments.py new rocket,four >new.log
python -u extra.py >extra.log
python -u seam.py
python -u blendcheck.py >blend.log
python summarize.py
