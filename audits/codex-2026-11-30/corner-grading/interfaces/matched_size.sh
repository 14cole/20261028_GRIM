#!/usr/bin/env bash
set -eu
checkout=${1:?GHOST}
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for scene in gap thin; do
    n=$(python - "$scene" <<'PY'
import json,sys
from pathlib import Path
scene=sys.argv[1]
r=Path('results')
read=lambda n,q:json.loads((r/f'{scene}-n{n}-r{q:.2f}-p3-compressed-0.json').read_text())['unknowns']
slope=(read(40,1)-read(12,1))/(40-12)
print(round(40+(read(40,.22)-read(40,1))/slope))
PY
)
    taskset -c "${CPU:-2}" python run.py "$checkout" "$scene" "$n" 1 3 compressed 0
done
