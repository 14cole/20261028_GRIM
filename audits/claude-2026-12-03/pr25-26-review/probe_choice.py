"""What Automatic would pick and the planner's cost for each candidate.  python probe_choice.py <root> <GHz> geo1 geo2 ..."""
import sys, json
from pathlib import Path
root, f = sys.argv[1], float(sys.argv[2]); sys.path.insert(0, str(Path(root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget
from ghost_backend.execution.selection import select_backend
from ghost_backend.linalg.refined_lu import linear_precision
for geo in sys.argv[3:]:
    snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
    o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization=__import__("os").environ.get("FZ", "automatic"), mesh_strategy="global", basis_order=1, mesh_grading=False, **({"ram_budget_gib": float(__import__("os").environ["BUDGET"])} if "BUDGET" in __import__("os").environ else {}), **({"dense_residual_storage": __import__("os").environ["STORAGE"]} if "STORAGE" in __import__("os").environ else {})))
    with cpu_allocation_scope(fresh_cpu_budget(interactive=True)), execution_scope(o, limit_blas=True), linear_precision("double"):
        r = select_backend(dict(geometry_snapshot=snap, frequencies_ghz=[f], elevations_deg=[float(x) for x in np.arange(0, 360, 2.0)], geometry_units="meters"), o)
    print(geo, __import__("os").environ.get("BUDGET"), __import__("os").environ.get("STORAGE"), "| chosen:", {k: r.get(k) for k in ("selected", "reason", "objective", "ranking", "automatic_policy", "model", "cost_source", "dense_margin_fraction", "exclusions", "optimality_guaranteed")}, "| candidates:", json.dumps(r.get("candidates"), default=str)[:700], "| keys:", sorted(k for k in r if k not in ("meshes", "candidates"))[:25])
