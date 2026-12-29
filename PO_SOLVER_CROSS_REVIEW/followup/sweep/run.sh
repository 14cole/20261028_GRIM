#!/bin/bash
set -eu
root=$(git -C "$1" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = 91c53fe8c1774ec8b623cfed70f16566618f332d
export PYTHONPATH="$root:$root/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
gcc -O3 -fPIC -shared phase.c -lm -o phase.so
echo 'case,mode,looks,frequencies,cpu_s,wall_s,peak_mib,mixed_paths' >timing.csv
for test in grid band; do
 for coated in 0 1; do
  for mode in batch mask fused single tile; do
   python -u benchmark.py "$coated" "$mode" "$test"
  done
 done
done
python report.py
python checks.py >checks.log
