"""Uniform wrappers: every method returns {'TE': complex array, 'TM': complex array} plus bookkeeping.

GRIM_ROOT must point at an export of main at 0ebf027.
"""
import os, sys, time
from pathlib import Path
import numpy as np
import fixtures

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ["GRIM_ROOT"])
sys.path.insert(0, str(ROOT / "tools" / "GHOST")); sys.path.insert(0, str(HERE / "vendor"))


def rel(f, ref):
    """Phase-sensitive: max |f - ref| / max |ref|."""
    return float(np.max(np.abs(np.asarray(f) - np.asarray(ref))) / np.max(np.abs(ref)))


def rms(f, ref):
    return float(np.sqrt(np.mean(np.abs(np.asarray(f) - np.asarray(ref))**2)) / np.max(np.abs(ref)))


def ghost(text, ghz, angles, threads=1, certified=False, **options):
    """Shipping solver. certified=True runs the Automatic mesh search at the Standard target."""
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
    import ghost_backend.twod.solver as solver
    snap = build_geometry_snapshot(*parse_geometry(text))
    t = time.perf_counter()
    with cpu_allocation_scope(threads):
        if certified:
            from ghost_backend.runs.quality import accuracy_target_policy
            opts = dict(efficient_defaults(), assembly_threads=threads, blas_threads=threads); opts.update(options)
            result = solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[float(ghz)],
                elevations_deg=[float(a) for a in angles], geometry_units="meters",
                mesh_convergence_policy=accuracy_target_policy("standard"), execution_options=opts)
        else:
            opts = dict(assembly_threads=threads, blas_threads=threads, mesh_strategy="global", basis_order=1); opts.update(options)
            result = solver.solve_monostatic_rcs_2d(snap, [float(ghz)], [float(a) for a in angles], geometry_units="meters",
                                                    strict_quality_gate=True, execution_options=opts)
    wall = time.perf_counter() - t
    meta = result["metadata"]
    out = {}
    for label, pol in (("VV", "TE"), ("HH", "TM")):
        rows = list(result["co_solved_samples"][label])
        out[pol] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
    out["info"] = dict(wall_s=wall, backend=meta.get("linear_backend"), panels=meta.get("panel_count"),
                       unknowns=meta.get("dense_largest_system") or meta.get("linear_node_count"),
                       degree=meta.get("polynomial_degree"), certified=meta.get("mesh_convergence_certified"),
                       residual=meta.get("residual_norm_max"), quality_passed=(meta.get("quality_gate") or {}).get("passed"))
    return out


def split_edges(vertices, max_length):
    """Insert collinear vertices so no edge exceeds max_length. The curve is unchanged."""
    v = np.asarray(vertices, float); out = []
    for a, b in zip(v, np.roll(v, -1, axis=0)):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / max_length)))
        out.extend(a + (b - a) * (i / n) for i in range(n))
    return np.array(out)


def split_graded(vertices, max_length, depth):
    """Collinear vertices so that no piece exceeds max_length and only the two pieces touching each ORIGINAL
    vertex are halved `depth` times toward it.  Used with make_mesh(depth=0): the prototype's own make_mesh
    grades toward every vertex it is given, including collinear ones, which multiplies the unknowns by about
    2*depth on electrically long edges (27,000 unknowns and an 11 GiB matrix for my wedge at 15 GHz)."""
    v = np.asarray(vertices, float); out = []
    for a, b in zip(v, np.roll(v, -1, axis=0)):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / max_length)))
        end = (1.0 / n) * 0.5 ** np.arange(1, depth + 1)
        t = np.unique(np.r_[np.arange(n) / n, end, 1 - end])
        out.extend(a + (b - a) * x for x in t[t < 1])
    return np.array(out)


def nystrom(name, ghz, angles, order=6, depth=2, panel_wavelengths=1.0, sides=1440, heldout=False, mesh="corner", **kw):
    """Codex's direct-trace prototype (vendor/codex_coated.py, unmodified) on one of my fixtures.

    Long edges are pre-split into collinear pieces of at most panel_wavelengths (in the coating medium).
    """
    import codex_coated
    outer, core, eps, mu = fixtures.get(name, sides)
    lam = fixtures.C0 / (ghz * 1e9) / np.sqrt(abs(eps * mu))
    t = time.perf_counter()
    if mesh == "corner":   # my meshing: grade only toward true corners
        o, c = split_graded(outer, panel_wavelengths * lam, depth), split_graded(core, panel_wavelengths * lam, depth)
        res = codex_coated.solve(o, c, ghz, eps, mu, np.asarray(angles, float), order=order, depth=0, heldout=heldout, **kw)
    else:                  # "every": the prototype's make_mesh grading toward every (also collinear) vertex
        o, c = split_edges(outer, panel_wavelengths * lam), split_edges(core, panel_wavelengths * lam)
        res = codex_coated.solve(o, c, ghz, eps, mu, np.asarray(angles, float), order=order, depth=depth, heldout=heldout, **kw)
    out = dict(TE=res["fields"]["TE"], TM=res["fields"]["TM"])
    d = res["diagnostics"]
    out["info"] = dict(wall_s=time.perf_counter() - t, unknowns=d["TM"]["system_size"], order=order, depth=depth, mesh=mesh,
                       condition=dict(TE=d["TE"]["condition_estimate"], TM=d["TM"]["condition_estimate"]),
                       residual=max(d["TE"]["max_relative_residual"], d["TM"]["max_relative_residual"]),
                       heldout={p: d[p].get("max_heldout_abs_residual_by_equation") for p in ("TE", "TM")} if heldout else None)
    return out


TIGHT_POLICY = dict(rms_limit_db=0.002, max_abs_limit_db=0.01, complex_rms_limit=5e-5, complex_max_limit=1e-4,
                    phase_rms_limit_deg=0.02, phase_max_limit_deg=0.1)


def automatic(text, ghz, angles, threads=2, policy=None, **options):
    """Shipping Automatic (certified entry, efficient defaults) on any geometry text.

    policy None: the Standard target.  Otherwise mesh-convergence limits, e.g. TIGHT_POLICY (1e-4 complex change).
    Returns the fields plus what the search did: whether the hp path was used, why not, and every step.
    """
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
    from ghost_backend.runs.quality import accuracy_target_policy
    import ghost_backend.twod.solver as solver
    snap = build_geometry_snapshot(*parse_geometry(text))
    opts = dict(efficient_defaults(), assembly_threads=threads, blas_threads=threads); opts.update(options)
    t = time.perf_counter()
    with cpu_allocation_scope(threads):
        result = solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[float(ghz)],
            elevations_deg=[float(a) for a in angles], geometry_units="meters",
            mesh_convergence_policy=accuracy_target_policy("standard") if policy is None else dict(policy), execution_options=opts)
    wall = time.perf_counter() - t
    meta = result["metadata"]; am = meta.get("adaptive_mesh") or {}
    out = {pol: np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][label]])
           for label, pol in (("VV", "TE"), ("HH", "TM"))}
    out["info"] = dict(wall_s=wall, backend=meta.get("linear_backend"), panels=meta.get("panel_count"),
                       unknowns=meta.get("dense_largest_system") or meta.get("linear_node_count"), degree=meta.get("polynomial_degree"),
                       certified=meta.get("mesh_convergence_certified"), hp_used=am.get("used"), hp_reason=am.get("reason"),
                       final_backend=am.get("final_backend"),
                       steps=[dict(degree=s.get("polynomial_degree"), nodes=s.get("nodes"), panels=s.get("panels"), coarsening=s.get("coarsening"),
                                   seconds=s.get("seconds"), backend=s.get("backend"), status=s.get("status", "ok")) for s in am.get("steps", [])])
    return out

