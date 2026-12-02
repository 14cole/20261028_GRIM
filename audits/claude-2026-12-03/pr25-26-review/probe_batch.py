"""Batch submission forecast per unit.  python probe_batch.py <root> <geo> <GHz> <factorization>"""
import sys, json
from pathlib import Path
root, geo, f, fz = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]; sys.path.insert(0, str(Path(root).resolve() / "tools" / "GHOST"))
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import execution_scope, cpu_allocation_scope
from ghost_backend.hpc.scheduler import predict_2d_resources_many
o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=fz, mesh_strategy="global", basis_order=1, mesh_grading=False))
with cpu_allocation_scope(4), execution_scope(o, limit_blas=True):
    r = predict_2d_resources_many(geo, [f], ["TE", "TM"], "meters", 200000, n_angles=180, solver_method="auto")
for key, v in r.items():
    m = v.get("memory_estimate") or {}
    print(Path(geo).name, fz, key, "peak_gb", round(v.get("peak_gb", float("nan")), 3), "| memory model", m.get("model"), "peak", round(m.get("peak_bytes", 0) / 2**30, 3), "solver_peak", round(m.get("solver_peak_bytes", 0) / 2**30, 3),
          "| candidates", {k: (round(c.get("peak_gb", 0), 3), c.get("memory_model", c.get("model"))) for k, c in (v.get("backend_candidates") or {}).items()}, "| keys", sorted(v)[:14])
