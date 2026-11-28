import json, os, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
parsed = parse_geometry(fixture.text(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])))
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
angles = np.arange(0.0, 360.0, 1.0)
t = time.perf_counter()
with cpu_allocation_scope(2):
    r = solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], angles.tolist(), geometry_units="meters", strict_quality_gate=True,
        execution_options=dict(factorization="compressed", assembly_threads=2, blas_threads=2, mesh_strategy="global", basis_order=1))
m = r["metadata"]
print(round(time.perf_counter() - t, 1), m.get("linear_backend"), m.get("panel_count"), m.get("dense_largest_system"), m.get("residual_norm_max"))
def find(o, key, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key: print(path, json.dumps(v)[:600])
            find(v, key, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o[:6]): find(v, key, path + f"[{i}]")
find(m, "sweep_compression")
