"""One bistatic (or monostatic) run through the public fresh-run API, in this process.
python run.py <tree> <geo> <freqs,> <mode> <out_prefix> [key=value ...]
mode: survey | certified | mono_auto.  keys: basis_order, factorization, mesh_strategy, mesh_grading,
enforce_mesh_density, panels_per_wavelength, panels_per_primitive, workers, precision.
Writes <out>.json (metadata summary, wall, peak RSS, factorised matrix sizes) and <out>.npz (VV, HH as [freq, inc, obs])."""
import sys, time, json, resource
from pathlib import Path
T0 = time.monotonic()
tree, geo, freqs, mode, out = sys.argv[1:6]
kv = dict(a.split("=") for a in sys.argv[6:])
sys.path.insert(0, tree + "/tools/GHOST")
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); from fixtures import INC, OBS
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver as S
conv = lambda v: int(v) if v.lstrip("-").isdigit() else {"true": True, "false": False}.get(v, v)
kv = {k: conv(v) for k, v in kv.items()}
workers = kv.pop("workers", 1); precision = kv.pop("precision", "double")
density = {k: kv.pop(k) for k in ("panels_per_wavelength", "panels_per_primitive") if k in kv}
freqs = [float(f) for f in freqs.split(",")]
snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
rec = dict(tree=Path(tree).name, geo=Path(geo).name, freqs=freqs, mode=mode, controls=dict(kv, **density)); sizes = []
try:
    if mode == "mono_auto":
        o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, ram_budget_gib=10))
        kw = dict(geometry_snapshot=snap, frequencies_ghz=freqs, elevations_deg=[float(a) for a in INC], geometry_units="meters")
        solve, cert = S.solve_monostatic_rcs_2d_certified, True
    else:
        from ghost_backend.runs.controls import run_control_options, specified_mesh_snapshot
        controls = dict(kv); controls.setdefault("factorization", "dense"); controls.setdefault("mesh_strategy", "global")
        o = run_control_options(controls, ram_budget_gib=10)
        snap = specified_mesh_snapshot(snap, density)
        if density:
            snap = dict(snap, **{"_2d_" + k: v for k, v in density.items()}) if not any(k.startswith("_2d_panels") for k in snap) else snap
        kw = dict(geometry_snapshot=snap, frequencies_ghz=freqs, incidence_angles_deg=[float(a) for a in INC],
                  observation_angles_deg=[float(a) for a in OBS], geometry_units="meters")
        cert = mode == "certified"
        solve = S.solve_bistatic_rcs_2d_certified if cert else S.solve_bistatic_rcs_2d_survey
        if mode == "survey_nogate":   # reference only: same solver, quality gate reported instead of enforced
            import functools; solve = S.solve_bistatic_rcs_2d; kw.update(strict_quality_gate=False, compute_condition_number=True)
    import scipy.linalg as sl
    _orig = sl.lu_factor
    def spy(a, *args, **kwargs):
        sizes.append(int(a.shape[0])); return _orig(a, *args, **kwargs)
    sl.lu_factor = spy
    with opt.cpu_allocation_scope(4), opt.execution_scope(o, limit_blas=True), linear_precision(precision):
        r = run_fresh(solve, kw, o, precision, cert, frequency_workers=workers)
    m = r["metadata"]
    rec.update(ok=True, panels=m.get("panel_count"), degree=m.get("polynomial_degree"), nodes=m.get("linear_node_count"),
               certified=m.get("mesh_convergence_certified"), survey=m.get("survey_mode"), backend=m.get("linear_backend"),
               gate=(m.get("quality_gate") or {}).get("passed"), condition=m.get("condition_est_max"), residual=m.get("residual_norm_max"),
               ppw=m.get("panels_per_wavelength"), ppp=m.get("panels_per_primitive"), warnings=m.get("warnings"),
               meta_keys=sorted(m.keys()))
    arrs = {}
    for pol in ("VV", "HH"):
        rows = r["co_solved_samples"][pol]
        if mode == "mono_auto":
            a = np.full((len(freqs), len(INC)), np.nan, complex)
            for x in rows:
                a[freqs.index(float(x["frequency_ghz"])), INC.index(float(x.get("elevation_deg", x.get("theta_inc_deg"))))] = complex(x["rcs_amp_real"], x["rcs_amp_imag"])
        else:
            a = np.full((len(freqs), len(INC), len(OBS)), np.nan, complex)
            if pol == "VV": rec["row_keys"] = sorted(rows[0].keys()); rec["first_rows"] = [{k: v for k, v in x.items() if "deg" in k or "freq" in k} for x in rows[:20]]
            ik = next(k for k in rows[0] if "inc" in k and "deg" in k); ok_ = next(k for k in rows[0] if ("obs" in k or "scat" in k) and "deg" in k)
            for x in rows:
                a[freqs.index(float(x["frequency_ghz"])), INC.index(float(x[ik])), OBS.index(float(x[ok_]))] = complex(x["rcs_amp_real"], x["rcs_amp_imag"])
        arrs[pol] = a
    np.savez(out + ".npz", **arrs); rec["nan"] = int(sum(np.isnan(a).sum() for a in arrs.values()))
except Exception as e:
    import traceback
    rec.update(ok=False, error=type(e).__name__, message=str(e)[:700], where=traceback.format_exc().strip().splitlines()[-3][:200])
rec["lu_sizes"] = sizes
rec["wall_in_process"] = round(time.monotonic() - T0, 2)
rec["peak_rss_mb"] = round(max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 1024, 1)
Path(out + ".json").write_text(json.dumps(rec, indent=1, default=str))
print(json.dumps({k: v for k, v in rec.items() if k not in ("meta_keys", "first_rows", "row_keys", "warnings")}, default=str)[:900], flush=True)
