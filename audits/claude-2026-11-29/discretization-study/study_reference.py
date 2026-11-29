"""References for every fixture and frequency, each from two independent boundary-integral codes.

  GRIM_ROOT=<0ebf027> python study_reference.py [case ...]

Primary: Codex's Nyström prototype at high order and deep corner grading.  Cross-check: shipping GHOST at P3 on
two fine meshes.  The reference uncertainty stored with each case is the larger of the primary's last-refinement
change and its distance from GHOST's finest result.  (For the bare conductor only GHOST can be used.)
"""
import json, sys, time
import numpy as np
import methods, fixtures
sys.path.insert(0, "vendor"); import analytic_cylinder

A2 = np.arange(0.0, 360.0, 2.0); A1 = np.arange(0.0, 360.0, 1.0)
CASES = {  # name: (fixture, GHz, angles, nystrom levels [(order, depth, panel wavelengths)], ghost levels [(P, ppw, backend)])
    "wedge_2.5":          ("wedge", 2.5, A1, [(12, 10, 1.0), (12, 14, 1.0)], [(3, 80, "dense"), (3, 160, "dense")]),
    "wedge_15":           ("wedge", 15.0, A2, [(12, 8, 1.0), (14, 12, 1.0)], [(3, 20, "compressed"), (3, 40, "compressed")]),
    "wedge_magnetic_2.5": ("wedge_magnetic", 2.5, A2, [(12, 10, 1.0), (12, 14, 1.0)], [(3, 80, "dense"), (3, 160, "dense")]),
    "gap_2.5":            ("gap", 2.5, A2, [(12, 10, 0.25), (12, 14, 0.25)], [(3, 80, "dense"), (3, 160, "dense")]),
    "shell_2.5":          ("shell", 2.5, A2, [(12, 10, 1.0), (12, 14, 1.0)], [(3, 80, "dense"), (3, 160, "dense")]),
    "shell_15":           ("shell", 15.0, A2, [(12, 8, 1.0), (14, 12, 1.0)], [(3, 20, "compressed"), (3, 40, "compressed")]),
    "bare_core_2.5":      ("bare_core", 2.5, A2, [], [(3, 80, "dense"), (3, 160, "dense"), (3, 320, "dense")]),
    "bare_core_15":       ("bare_core", 15.0, A2, [], [(3, 40, "dense"), (3, 80, "dense")]),
    "cylinder360_2.5":    ("cylinder", 2.5, A2, [(8, 1, 1.0), (10, 2, 1.0)], [(3, 40, "dense"), (3, 80, "dense")]),
}
SIDES = {"cylinder360_2.5": 360}
import os
for case in sys.argv[1:] or list(CASES):
    if os.path.exists(f"results/ref/{case}.json"):
        continue
    name, ghz, angles, ny_levels, gh_levels = CASES[case]
    sides = SIDES.get(case, 1440)
    record = dict(case=case, fixture=name, ghz=ghz, angles=len(angles), nystrom=[], ghost=[])
    save = dict(angles_deg=angles)
    ny, gh = [], []
    for order, depth, pw in ny_levels:
        r = methods.nystrom(name, ghz, angles, order=order, depth=depth, panel_wavelengths=pw, sides=sides)
        ny.append(r); record["nystrom"].append(dict(panel_wavelengths=pw, **r["info"]))
        for p in ("TE", "TM"): save[f"nystrom_o{order}_d{depth}_{p}"] = r[p]
    for degree, ppw, backend in gh_levels:
        r = methods.ghost(fixtures.geo_text(name, ppw, sides), ghz, angles, threads=4, factorization=backend, basis_order=degree)
        gh.append(r); record["ghost"].append(dict(ppw=ppw, **r["info"]))
        for p in ("TE", "TM"): save[f"ghost_p{degree}_{ppw}ppw_{p}"] = r[p]
    primary, check = (ny, gh) if ny else (gh, None)
    unc = {}
    for p in ("TE", "TM"):
        save["ref_" + p] = primary[-1][p]
        last = methods.rel(primary[-2][p], primary[-1][p])
        cross = methods.rel(check[-1][p], primary[-1][p]) if check else None
        unc[p] = dict(last_refinement=last, independent_cross_check=cross, ghost_last_refinement=methods.rel(gh[-2][p], gh[-1][p]),
                      uncertainty=max(last, cross or 0.0))
    record["uncertainty"] = unc
    if name == "cylinder":
        outer, core, eps, mu = fixtures.get(name, sides)
        record["analytic_vs_reference"] = {}
        for p in ("TE", "TM"):
            exact = analytic_cylinder.stored_amplitude(p, ghz, angles, 0.050, 0.040, eps, mu, (0.012, -0.007))
            save["analytic_" + p] = exact
            record["analytic_vs_reference"][p] = methods.rel(save["ref_" + p], exact)
    np.savez_compressed(f"results/ref/{case}.npz", **save)
    json.dump(record, open(f"results/ref/{case}.json", "w"), indent=1, default=str)
    print(case, {p: "%.1e" % unc[p]["uncertainty"] for p in unc}, record.get("analytic_vs_reference"), flush=True)
