"""Production hierarchical solve with every right-hand-side batch captured and re-checked independently.

  GRIM_ROOT=<tree> python angle_checks.py <label> <out_prefix> [ram_gib]

For each batch that went through the sweep solver, and each of its columns, this recomputes with its own
formulas (nothing from the factor's error routines):
  retained   max|A~x-b| / (lower_norm*max|x| + max|b|)          A~ = retained compressed operator
  scaled     the same in the operator's row/column scaling
  exact      max|E x-b| / (norm*max|x| + max|b|) on rows E evaluated fresh from the oracle:
             (a) the operator's own sample rows, (b) 96 other rows chosen at random
"""
import json, os, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.linalg.sweep as sweep

label, prefix = sys.argv[1:3]
ram = float(sys.argv[3]) if len(sys.argv) > 3 else None
LIMIT = 1e-12
batches = []


def exact_rows(a, rows):
    get = getattr(a.oracle, "get", None)
    if get is not None:
        return np.asarray(get(rows, np.arange(a.n)))
    return np.asarray(a.oracle.get_with_error(rows, np.arange(a.n))[0])


def independent(factor, x, b):
    a = factor.a
    r = a @ x - b
    xmax, bmax = np.max(abs(x), axis=0), np.max(abs(b), axis=0)
    lower = max(float(np.max(a.row_norm - a.row_error)), 0.0)
    retained = np.max(abs(r) + a.row_error[:, None] * xmax[None, :], axis=0) / np.maximum(lower * xmax + bmax, 1e-300)
    rows_s, cols_s = a.compression_rows[a.position], a.compression_columns[a.position]
    den_s = np.maximum(a.dimensionless_norms[0] * np.max(abs(x) / cols_s[:, None], axis=0) + np.max(abs(b) * rows_s[:, None], axis=0), 1e-300)
    scaled = np.max(abs(r) * rows_s[:, None], axis=0) / den_s
    out = dict(retained=retained, scaled=scaled)
    rng = np.random.default_rng(20261128)
    own = np.asarray(a.order[a.sample_rows])
    other = rng.choice(np.setdiff1d(np.arange(a.n), own), size=min(96, a.n - len(own)), replace=False)
    for name, rows in (("exact_sample_rows", own), ("exact_other_rows", other)):
        E = exact_rows(a, rows)
        e = E @ x - b[rows]
        phys = np.max(abs(e), axis=0) / np.maximum(a.operator_norm * xmax + bmax, 1e-300)
        scal = np.max(abs(e) * rows_s[rows, None], axis=0) / den_s
        out[name] = np.maximum(phys, scal)
        if name == "exact_sample_rows":
            stored = np.empty_like(a.sample_values); stored[:, a.order] = a.sample_values
            out["stored_rows_match_oracle"] = float(np.max(abs(stored - E)) / max(float(np.max(abs(E))), 1e-300))
    return out


real = sweep.solve
def captured(factor, rhs, basis_state=None, setting=None, hint=None):
    before = dict(factor.event.get("sweep_compression") or {})
    x = real(factor, rhs, basis_state, setting, hint)
    after = dict(factor.event.get("sweep_compression") or {})
    entry = dict(n=int(rhs.shape[0]), columns=int(rhs.shape[1]), factor=type(factor).__name__,
                 operator=type(factor.a).__name__, tolerance=getattr(factor.a, "tolerance", None),
                 solved_in_batch=after.get("solved_columns", 0) - before.get("solved_columns", 0),
                 fallback_batches=after.get("fallback_batches", 0) - before.get("fallback_batches", 0),
                 retained_basis=after.get("retained_basis_columns"))
    if hasattr(factor.a, "sample_values"):
        t = time.perf_counter()
        entry["checks"] = independent(factor, np.asarray(x), np.asarray(rhs, complex))
        entry["independent_check_seconds"] = time.perf_counter() - t
    batches.append(entry)
    return x
sweep.solve = captured
for module in list(sys.modules.values()):                      # callers that imported the function by name
    if module is not None and getattr(module, "solve", None) is real and module is not sweep:
        module.solve = captured

parsed = parse_geometry(fixture.text())
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
angles = np.arange(0.0, 360.0, 1.0)
options = dict(factorization="compressed", assembly_threads=2, blas_threads=2, mesh_strategy="global", basis_order=1)
if ram is not None:
    os.environ["GHOST_MAX_SOLVE_GB"] = str(ram)
t = time.perf_counter()
report = dict(tree=label, ram_cap_gib=ram, angles=len(angles))
try:
    with cpu_allocation_scope(2):
        result = solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], angles.tolist(), geometry_units="meters",
                                                strict_quality_gate=True, execution_options=options)
    meta = result["metadata"]
    arrays = {}
    for channel, rows in result["co_solved_samples"].items():
        rows = list(rows)
        for key in sorted(rows[0]):
            try: arrays[f"{channel}_{key}"] = np.array([float(r[key]) for r in rows])
            except (TypeError, ValueError): pass
    np.savez_compressed(prefix + "_fields.npz", **arrays)
    report.update(outcome="solved", linear_backend=meta.get("linear_backend"), panels=meta.get("panel_count"),
                  unknowns=meta.get("dense_largest_system"), residual_norm_max=meta.get("residual_norm_max"),
                  stage_seconds=(meta.get("runtime_profile") or {}).get("stage_seconds"),
                  sweep=[{k: v for k, v in (e or {}).items()} for e in (meta.get("compressed_factors") or [])])
except Exception as exc:
    report["outcome"] = type(exc).__name__ + ": " + str(exc)[:300]
report["wall_s"] = round(time.perf_counter() - t, 2)
report["peak_rss_mib"] = round([int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM")][0] / 1024, 1)
summary, save = [], {}
for i, e in enumerate(batches):
    row = {k: v for k, v in e.items() if k != "checks"}
    if "checks" in e:
        for name, value in e["checks"].items():
            if isinstance(value, float):
                row[name] = value
            else:
                save[f"batch{i}_{name}"] = value
                row["max_" + name] = float(np.max(value)); row["columns_over_limit_" + name] = int(np.sum(value > LIMIT))
    summary.append(row)
np.savez_compressed(prefix + "_errors.npz", **save)
report["batches"] = summary
json.dump(report, open(prefix + ".json", "w"), indent=1, default=str)
print(label, report["outcome"], report.get("linear_backend"), report.get("unknowns"), report["wall_s"], "s", report["peak_rss_mib"], "MiB")
for row in summary:
    print("  ", {k: (f"{v:.2e}" if isinstance(v, float) else v) for k, v in row.items() if k not in ("factor", "operator")})
