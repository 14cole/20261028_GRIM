"""One single-frequency solve of the airfoil, timed.  python one.py <root> <geo> <freq_ghz> <case> <out_prefix>
case = <entry>:<key=value,...>   entry: single (GUI "Solve specified mesh") | auto (GUI "Find converged mesh automatically")
Times only the solve (imports and geometry parsing excluded). 180 angles, both polarizations, inches, double precision, 4 threads."""
import sys, time, json
from pathlib import Path
root, geo, f, case, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
sys.path.insert(0, root + "/tools/GHOST")
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S
entry, _, kv = case.partition(":")
extra = {}
for item in filter(None, kv.split(",")):
    k, v = item.split("="); extra[k] = int(v) if v.isdigit() else {"true": True, "false": False}.get(v, v)
kw = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path(geo).read_text())), frequencies_ghz=[f],
          elevations_deg=[float(x) for x in range(0, 360, 2)], geometry_units="inches")
base = dict(opt.EFFICIENT_DEFAULTS) if entry == "auto" else dict(opt.EFFICIENT_DEFAULTS, mesh_strategy="global")
o = opt.validate_options(dict(base, ram_budget_gib=10, **extra)); cert = entry == "auto"
rec = dict(case=case, frequency=f); t = time.monotonic()
try:
    with opt.cpu_allocation_scope(4), opt.execution_scope(o, limit_blas=True), linear_precision("double"), compact_samples():
        r = run_fresh(S.solve_monostatic_rcs_2d_certified if cert else S.solve_monostatic_rcs_2d_survey, kw, o, "double", cert, frequency_workers=1)
    rec["seconds"] = round(time.monotonic() - t, 2); m = r["metadata"]; rp = m.get("runtime_profile") or {}
    rec.update(panels=m.get("panel_count"), degree=m.get("polynomial_degree"), backend=m.get("linear_backend"), certified=m.get("mesh_convergence_certified"),
               gate=(m.get("quality_gate") or {}).get("passed"), condition=m.get("condition_est_max"), residual=m.get("residual_norm_max"), warnings=m.get("warnings"),
               steps=[(s.get("panels"), s.get("polynomial_degree"), s.get("backend"), s.get("status")) for s in (m.get("adaptive_mesh") or {}).get("steps", [])],
               stage_seconds={k: round(v, 2) for k, v in sorted((rp.get("stage_seconds") or {}).items(), key=lambda x: -x[1])[:5]})
    np.savez(out + ".npz", **{n: np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in r["co_solved_samples"][c]]) for n, c in (("TE", "VV"), ("TM", "HH"))})
except Exception as e:
    rec.update(seconds=round(time.monotonic() - t, 2), error=type(e).__name__, message=str(e)[:400])
Path(out + ".json").write_text(json.dumps(rec, indent=1, default=str)); print(json.dumps(rec, default=str)[:600], flush=True)
