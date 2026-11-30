"""Realized first mesh of shipping Automatic, captured before assembly (no solve), and the corner-spacing verdict.

  GRIM_ROOT=<0ebf027> python guard.py            writes results/guard.json for every grading job input

For every protected vertex (corner or junction) and every panel leaving it, the first panel's length.
Verdict as in Codex's four-layer/guards.py: a graded input passes only if no ray's first panel is longer than on
the ungraded input ("all sides"); the "majority" variant passes if at most half are longer.
Also recorded per mesh: the shortest and longest panel, the largest panel length in units of the local... (kept
simple: in units of the shortest wavelength), and the largest ratio of adjacent panel lengths.
"""
import json, time
import numpy as np
import fx, routes
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.twod.adaptive_geometry import protected_vertices


class Ready(BaseException):
    pass


def realized(text, ghz):
    snap = build_geometry_snapshot(*parse_geometry(text)); protected = protected_vertices(snap, 1); build = solver._build_panels
    got = {}

    def capture(*args, **kw):
        panels = build(*args, **kw); rays = {}
        for panel in panels:
            for x, y in ((panel.p0, panel.p1), (panel.p1, panel.p0)):
                if protected.at(x):
                    v = np.asarray(y) - x; h = float(np.linalg.norm(v))
                    rays["%.7f %.7f | %.4f %.4f" % (*x, *(np.round(v / h, 4) + 0.0))] = h
        lengths = np.array([float(np.linalg.norm(np.asarray(p.p1) - p.p0)) for p in panels])
        got.update(panels=len(panels), rays=rays, shortest=float(lengths.min()), longest=float(lengths.max()))
        raise Ready()
    solver._build_panels = capture
    t = time.perf_counter()
    try:
        with cpu_allocation_scope(1):
            solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[ghz], elevations_deg=list(np.arange(0, 360, 2.0)),
                geometry_units="meters", mesh_convergence_policy=routes.six_limits(1e-3), execution_options=dict(efficient_defaults(), assembly_threads=1, blas_threads=1))
    except Ready:
        pass
    finally:
        solver._build_panels = build
    got["seconds"] = time.perf_counter() - t
    return got


if __name__ == "__main__":
    out = {}
    for name in ("twin", "gap", "junction", "mixed15"):
        ghz = fx.FIXTURES[name][0]; lam = fx.shortest_wavelength(name)
        base = realized(fx.text(name), ghz)
        for layers in (0, 2, 4, 8, 12):
            g = realized(fx.text(name, layers=layers), ghz)
            common = sorted(set(g["rays"]) & set(base["rays"]))
            ratio = np.array([g["rays"][k] / base["rays"][k] for k in common])
            longer = int(np.sum(ratio > 1.00001))
            out[f"{name}_L{layers}"] = dict(panels=g["panels"], rays=len(g["rays"]), rays_matched=len(common), longer=longer,
                median_ratio=float(np.median(ratio)), max_ratio=float(ratio.max()), min_ratio=float(ratio.min()),
                all_sides_pass=longer == 0, majority_pass=longer <= len(common) / 2,
                shortest_panel_m=g["shortest"], longest_panel_wavelengths=g["longest"] / lam, first_panels_m=sorted(g["rays"].values())[:4], seconds=g["seconds"])
            print(name, layers, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[f"{name}_L{layers}"].items() if k != "first_panels_m"}, flush=True)
    json.dump(out, open("results/guard.json", "w"), indent=1)
