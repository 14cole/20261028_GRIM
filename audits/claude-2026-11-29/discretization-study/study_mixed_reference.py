"""References for the mixed-material fixture.   GRIM_ROOT=<0ebf027> python study_mixed_reference.py [case ...]

No second code handles three media, so the reference is shipping GHOST at third order on two graded meshes
(element size and grading depth both changed), cross-checked against a different mesh family: GHOST's own
uniform meshes.  Uncertainty = larger of the graded pair's difference and the distance to the finest uniform
mesh; the uniform family converges slowly at corners, so that distance is an upper bound, not an estimate.
The geometry conventions were checked separately: with the same medium on both sides of the cut the fixture
reproduces the wedge reference to 2.3e-7 (TE) and 4.0e-8 (TM).
"""
import json, os, sys
import numpy as np
import methods, mixed

A = np.arange(0.0, 360.0, 2.0)
CASES = {  # case: (scale, GHz, uniform cross-check levels [(ppw, backend)])
    "mixed_x1_2.5": (1.0, 2.5, [(40, "dense"), (80, "dense")]),
    "mixed_x1_15": (1.0, 15.0, [(20, "compressed"), (40, "compressed")]),
    "mixed_x2_15": (2.0, 15.0, [(10, "compressed"), (20, "compressed")]),
}
os.makedirs("results/mixed_ref", exist_ok=True)
for case in sys.argv[1:] or list(CASES):
    if os.path.exists(f"results/mixed_ref/{case}.json"): continue
    scale, ghz, uniform = CASES[case]
    lam = mixed.shortest_wavelength(ghz)
    save, record = dict(angles_deg=A), dict(case=case, scale=scale, ghz=ghz, graded=[], uniform=[])
    g = []
    for div, layers in ((5, 8), (8, 12)):
        r = methods.ghost(mixed.text(scale=scale, layers=layers, fixed=lam / div), ghz, A, threads=4, factorization="dense", basis_order=3)
        g.append(r); record["graded"].append(dict(elements_per_wavelength=div, layers=layers, **r["info"]))
        for p in ("TE", "TM"): save[f"graded_{div}_{layers}_{p}"] = r[p]
        print(case, "graded", div, layers, r["info"]["unknowns"], "%.1f s" % r["info"]["wall_s"], flush=True)
    u = []
    for ppw, backend in uniform:
        try:
            r = methods.ghost(mixed.text(scale=scale, density=ppw), ghz, A, threads=4, factorization=backend, basis_order=3)
        except Exception as exc:
            record["uniform"].append(dict(ppw=ppw, backend_requested=backend, failed=type(exc).__name__ + ": " + str(exc)[:200])); continue
        u.append(r); record["uniform"].append(dict(ppw=ppw, backend_requested=backend, **r["info"]))
        for p in ("TE", "TM"): save[f"uniform_{ppw}_{p}"] = r[p]
        print(case, "uniform", ppw, r["info"]["unknowns"], "%.1f s" % r["info"]["wall_s"],
              {p: "%.1e" % methods.rel(r[p], g[-1][p]) for p in ("TE", "TM")}, flush=True)
    record["uncertainty"] = {}
    for p in ("TE", "TM"):
        save["ref_" + p] = g[-1][p]
        pair = methods.rel(g[0][p], g[1][p]); cross = methods.rel(u[-1][p], g[1][p]) if u else None
        record["uncertainty"][p] = dict(graded_pair=pair, finest_uniform=cross, uncertainty=max(pair, cross or 0.0))
    np.savez_compressed(f"results/mixed_ref/{case}.npz", **save)
    json.dump(record, open(f"results/mixed_ref/{case}.json", "w"), indent=1, default=str)
    print(case, record["uncertainty"], flush=True)
