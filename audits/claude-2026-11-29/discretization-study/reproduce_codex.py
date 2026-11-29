"""Codex's two resonance controls, rebuilt from the dimensions in its resonance/README.md with my own references,
my own probes and my own repair.   GRIM_ROOT=<0ebf027> python reproduce_codex.py results/codex_controls

A  square core: 50 mm square PEC centred (-4, 2) mm inside a 103 x 88 mm rectangle centred (3, -1) mm, vacuum
   and eps 2.25 and eps 2.25-0.0225j shells, at the core's (1,1) Dirichlet frequency and 0.9999 / 1.0001 of it.
   Reference: shipping GHOST P3 (bare square for the vacuum shell).
B  rectangular interface: the same rectangle around an inscribed 96-gon of radius 25 mm, vacuum shell, at the
   rectangle's own (1,1) Dirichlet frequency in air (2.2403937 GHz) and 0.98 / 1.02 of it.
   Reference: exact PEC circular cylinder (my series) and GHOST on the bare 96-gon.
   Also the square core at that frequency with vacuum, eps 2.25 and eps 2.25-0.0225j.
Prototype settings as Codex's: order 5, dyadic depth 4, no edge pre-splitting, near order 32.
"""
import json, sys
from pathlib import Path
import numpy as np
import methods, fixtures, nystrom_tools as nt
sys.path.insert(0, "vendor"); import analytic_cylinder

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
A = np.arange(0.0, 360.0, 2.0)
RECT = fixtures.rectangle(0.103, 0.088, (0.003, -0.001))
SQUARE = fixtures.rectangle(0.050, 0.050, (-0.004, 0.002))
GON = fixtures.circle(0.025, 96, (-0.004, 0.002))
F_CORE = lambda eps: fixtures.C0 * np.sqrt(2) / (2 * 0.050 * np.sqrt(eps)) / 1e9
F_OUTER = fixtures.C0 / 2 * np.hypot(1 / 0.103, 1 / 0.088) / 1e9
rows, save = [], {}


def run(tag, core, eps, ghz, reference, ref_note):
    fixtures.EXTRA["_c"] = (RECT, core, eps, 1.0)
    prob = nt.Problem(RECT, core, ghz, eps, 1.0, order=5, depth=4, panel_wavelengths=1e9, near_order=32)
    probes, check = nt.random_probes(RECT, core, 2026), nt.random_probes(RECT, core, 7, counts=(12, 8, 8))
    for pol in ("TE", "TM"):
        row = dict(case=tag, ghz=ghz, eps=str(eps), pol=pol, reference=ref_note, unknowns=2 * prob.n + prob.m)
        for route, p in (("ordinary", None), ("repaired", probes)):
            x, f, info, d = prob.solve(pol, A, p)
            row[route] = dict(error=methods.rel(f, reference[pol]), validation=prob.validation(pol, x, d, check), **info)
            save[f"{tag}_{pol}_{route}"] = f
        save[f"{tag}_{pol}_ref"] = reference[pol]
        rows.append(row)
        print(tag, pol, "ordinary %.4g  repaired %.3g   sv %.1e  ordinary validation %s" % (
            row["ordinary"]["error"], row["repaired"]["error"], row["ordinary"]["smallest_relative_singular_value"],
            {k: "%.1e" % v for k, v in row["ordinary"]["validation"].items()}), flush=True)
    json.dump(rows, open(out / "rows.json", "w"), indent=1, default=float)


def ghost_ref(core, eps, ghz):
    if eps == 1.0:
        fixtures.EXTRA["_r"] = (core, None, 1.0, 1.0)
    else:
        fixtures.EXTRA["_r"] = (RECT, core, eps, 1.0)
    a = methods.ghost(fixtures.geo_text("_r", 60), ghz, A, threads=2, factorization="dense", basis_order=3)
    b = methods.ghost(fixtures.geo_text("_r", 120), ghz, A, threads=2, factorization="dense", basis_order=3)
    return b, "GHOST P3 120 ppw (last change %.1e)" % max(methods.rel(a[p], b[p]) for p in ("TE", "TM"))


for eps in (1.0, 2.25, 2.25 - 0.0225j):
    for ratio in (0.9999, 1.0, 1.0001):
        ghz = F_CORE(np.real(eps)) * ratio
        ref, note = ghost_ref(SQUARE, eps, ghz)
        run(f"A_square_eps{eps}_x{ratio}", SQUARE, eps, ghz, ref, note)
for ratio in (0.98, 1.0, 1.02):
    ghz = F_OUTER * ratio
    exact = {p: analytic_cylinder.stored_amplitude(p, ghz, A, 0.025, None, 1.0, 1.0, (-0.004, 0.002)) for p in ("TE", "TM")}
    run(f"B_gon96_exactcircle_x{ratio}", GON, 1.0, ghz, exact, "exact circular PEC cylinder (radius 25 mm)")
    ref, note = ghost_ref(GON, 1.0, ghz)
    run(f"B_gon96_ghost_x{ratio}", GON, 1.0, ghz, ref, note + " on the bare 96-gon")
for eps in (1.0, 2.25, 2.25 - 0.0225j):
    ref, note = ghost_ref(SQUARE, eps, F_OUTER)
    run(f"B_square_eps{eps}_outer_mode", SQUARE, eps, F_OUTER, ref, note)
np.savez_compressed(out / "fields.npz", angles_deg=A, **save)
