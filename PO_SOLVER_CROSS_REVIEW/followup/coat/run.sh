#!/bin/sh
set -eu
root=$(git -C "$1" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = 91c53fe8c1774ec8b623cfed70f16566618f332d
export PYTHONPATH="$root:$root/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
for case in plates tilt cost zero
do
  python -u "$case.py" >"$case.log"
done
