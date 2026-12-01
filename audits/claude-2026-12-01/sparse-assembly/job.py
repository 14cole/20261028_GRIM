"""One solve in a fresh process (run under tree.py).
  GRIM_ROOT=<main export> python job.py <shipping|nested> <fixture> <GHz> <density> <fixed|auto> <threads> <out> [exhaustive]
Writes <out>.json (records, timings) and <out>.npz (complex fields, 180 angles).  `exhaustive` compares every far list
with exact coefficients before the solve continues."""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "claude-2026-11-30/survey-rebuttal"), str(HERE.parents[1] / "claude-2026-11-30/precision-review")]
import fx, multi, shapes            # fx puts GRIM_ROOT's GHOST on the path
mode, fixture, ghz, density, entry, threads, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], int(sys.argv[6]), sys.argv[7]
import nested, exhaustive
nested.install(mode)
if "exhaustive" in sys.argv: nested.HOOK[0] = exhaustive.check
if Path(fixture).exists(): text = Path(fixture).read_text()
else:
    ch, med = getattr(shapes, fixture)(); text = multi.geo(ch, med, density=density)
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
import ghost_backend.twod.solver as solver
snap = build_geometry_snapshot(*parse_geometry(text)); A = [float(a) for a in np.arange(0.0, 360.0, 2.0)]; rec = dict(argv=sys.argv[1:]); f = {}
try:
    t = time.perf_counter()
    with cpu_allocation_scope(threads):
        if entry == "auto":
            from ghost_backend.runs.quality import accuracy_target_policy
            opts = dict(efficient_defaults(), assembly_threads=threads, blas_threads=threads, factorization="compressed")
            r = solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[ghz], elevations_deg=A, geometry_units="meters",
                                                          mesh_convergence_policy=accuracy_target_policy("standard"), execution_options=opts)
        else:
            r = solver.solve_monostatic_rcs_2d(snap, [ghz], A, geometry_units="meters", strict_quality_gate=True,
                                               execution_options=dict(assembly_threads=threads, blas_threads=threads, mesh_strategy="global", basis_order=1, factorization="compressed"))
    m = r["metadata"]; rec.update(solve_s=time.perf_counter() - t, ok=True, backend=m.get("linear_backend"), unknowns=m.get("dense_largest_system"), panels=m.get("panel_count"),
        degree=m.get("polynomial_degree"), residual=m.get("residual_norm_max"), certified=m.get("mesh_convergence_certified"),
        stage_seconds=(m.get("runtime_profile") or {}).get("stage_seconds"), assembly_components=(m.get("assembly_components") or {}).get("seconds"),
        compressed=[c.get("compressed") for c in m.get("compressed_factors", [])][:2])
    for label, pol in (("VV", "TE"), ("HH", "TM")):
        f[pol] = np.array([complex(x["rcs_amp_real"], x["rcs_amp_imag"]) for x in r["co_solved_samples"][label]])
except Exception as exc:
    import traceback; rec.update(ok=False, refusal=type(exc).__name__ + ": " + str(exc)[:400], trace=traceback.format_exc()[-1500:])
rec["assemblies"] = nested.RECORDS; rec["inner_wall_s"] = time.perf_counter() - t0
np.savez(out + ".npz", **f); json.dump(rec, open(out + ".json", "w"), indent=1, default=str)
print(out, {k: v for k, v in rec.items() if k in ("ok", "refusal", "unknowns", "solve_s", "residual", "backend")})
for a in nested.RECORDS:
    print(" ", a["mode"], a["unknowns"], "evaluated %.3g" % a.get("evaluated", 0), "pairs %.3g" % a.get("panel_pairs", 0), {k: (v["coefficients"], round(v["seconds"], 1)) for k, v in a["phases"].items()},
          "err", a.get("scaled_sampled_row_error"), "fallback", len(a.get("fallback_lists", [])), "enrich", a.get("enrichments"), "rank", a.get("max_rank"), a.get("mean_rank"), a.get("exhaustive", {}).get("summary"))
