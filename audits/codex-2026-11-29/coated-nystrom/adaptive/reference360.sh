#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p full_angle_fixture
cp ../fixtures/asymmetric.geo full_angle_fixture/asymmetric.geo
python - <<'PY'
import json
from pathlib import Path
f=json.loads(Path('../fixtures/asymmetric.json').read_text())
f['angles_deg']=list(range(360))
Path('full_angle_fixture/asymmetric.json').write_text(json.dumps(f,indent=2)+'\n')
PY
for sub in 32 64; do
 taskset -c 0 python ../reference/run_reference.py "$1" full_angle_fixture full_angle_reference asymmetric "$sub" --order 2
done
