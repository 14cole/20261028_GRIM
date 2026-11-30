"""The three publication routes under test.  Each returns the published fields (or raises) plus every solve made."""
import time
import numpy as np
import fx
from fx import methods


def six_limits(target, factor=1.5):
    """Codex's scaling (interfaces/solve.py --six-limits)."""
    return dict(complex_max_limit=target, complex_rms_limit=0.5 * target, rms_limit_db=20 * target, max_abs_limit_db=100 * target,
                phase_rms_limit_deg=200 * target, phase_max_limit_deg=1000 * target, fine_factor=factor)


def _fields(result):
    return {pol: np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in result["co_solved_samples"][label]])
            for label, pol in (("VV", "TE"), ("HH", "TM"))}


def _step(result, seconds):
    m = result["metadata"]
    return dict(degree=m.get("polynomial_degree"), panels=m.get("panel_count"), unknowns=m.get("dense_largest_system") or m.get("linear_node_count"),
                condition=m.get("condition_est_max"), seconds=seconds, backend=m.get("linear_backend"))


def run(route, text, ghz, angles, target, threads=2):
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults, execution_scope
    import ghost_backend.twod.solver as solver
    snap = build_geometry_snapshot(*parse_geometry(text))
    policy = six_limits(target)
    base = dict(efficient_defaults(), assembly_threads=threads, blas_threads=threads)
    steps, observed = [], []
    finish = solver._finish_certified_2d_pair

    def tap(b, f, limits):                       # observation only: record each pair the shipping decision sees
        fb, ff = _fields(b), _fields(f)
        observed.append(dict(change={p: methods.rel(fb[p], ff[p]) for p in fb}, degrees=[b["metadata"].get("polynomial_degree"), f["metadata"].get("polynomial_degree")],
                             panels=[b["metadata"].get("panel_count"), f["metadata"].get("panel_count")],
                             condition=[b["metadata"].get("condition_est_max"), f["metadata"].get("condition_est_max")]))
        return finish(b, f, limits)
    solver._finish_certified_2d_pair = tap
    common = dict(frequencies_ghz=[float(ghz)], elevations_deg=[float(a) for a in angles], geometry_units="meters")
    try:
        with cpu_allocation_scope(threads):
            if route in ("S", "A"):
                opts = base if route == "S" else dict(base, mesh_strategy="global", basis_order=2)
                t = time.perf_counter()
                result = solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, mesh_convergence_policy=policy, execution_options=opts, **common)
                steps.append(_step(result, time.perf_counter() - t))
            elif route == "B":
                pair = []
                for degree in (2, 3):
                    t = time.perf_counter()
                    r = solver.solve_monostatic_rcs_2d(snap, strict_quality_gate=True, compute_condition_number=True,
                                                      execution_options=dict(base, mesh_strategy="global", basis_order=degree), **common)
                    steps.append(_step(r, time.perf_counter() - t)); pair.append(r)
                with execution_scope(dict(base, mesh_strategy="adaptive", basis_order=3)):
                    from ghost_backend.runs.quality import validate_mesh_convergence_policy
                    result = solver._finish_certified_2d_pair(pair[0], pair[1], validate_mesh_convergence_policy(policy))
            else:
                raise ValueError(route)
    finally:
        solver._finish_certified_2d_pair = finish
    meta = result["metadata"]; am = meta.get("adaptive_mesh") or {}
    info = dict(published_degree=meta.get("polynomial_degree"), published_panels=meta.get("panel_count"),
                published_unknowns=meta.get("dense_largest_system") or meta.get("linear_node_count"), certified=meta.get("mesh_convergence_certified"),
                quality_passed=(meta.get("quality_gate") or {}).get("passed"), hp_used=am.get("used"), hp_reason=am.get("reason"),
                hp_steps=[dict(degree=s.get("polynomial_degree"), nodes=s.get("nodes"), seconds=s.get("seconds")) for s in am.get("steps", [])],
                solves=steps, pairs=observed)
    return _fields(result), info, observed
