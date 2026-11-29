#!/usr/bin/env bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p other
python - <<'PY'
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path('../resonance').resolve()))
from scan import outer,core,angles,mode_frequency
for name,eps,where in [('vacuum_core',1.,'core'),('dielectric_core',2.25,'core')]:
 d=dict(name=name,outer_ccw=outer.tolist(),core_ccw=core.tolist(),frequency_ghz=mode_frequency(where,eps),
        eps_r=[eps,0.],mu_r=[1.,0.],angles_deg=angles.tolist())
 Path('other',name+'.json').write_text(json.dumps(d,indent=2)+'\n')
PY
for kind in vacuum_core dielectric_core; do
 for tau in 1e-3 1e-4; do
  taskset -c 0 python adaptive_run.py "other/$kind.json" "negative/${kind}_${tau}" --target "$tau"
 done
done
