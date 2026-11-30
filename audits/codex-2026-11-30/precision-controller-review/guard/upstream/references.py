"""References for the withheld fixtures.  GRIM_ROOT=<0ebf027> python references.py [name ...]

Shipping GHOST at fixed third order on two corner-graded meshes (never built by the Automatic search), plus
Codex's Nyström prototype where it applies (a coated conductor; a single conductor through a transparent shell).
Uncertainty per polarization = the largest disagreement among them.
"""
import json, os, sys
import numpy as np
import fx
from fx import methods, fixtures
import nystrom_tools as nt

A = np.arange(0.0, 360.0, 2.0)
os.makedirs("results/ref", exist_ok=True)
NYSTROM = {  # name: (outer, core, eps, mu)
    "notch": (fixtures.rectangle(0.19, 0.11, (0.004, 0.003)), fx.NOTCH, 1.0, 1.0),
    "coated_tri": (fx.TRI_OUTER, fx.TRI_CORE, 4.0 - 0.4j, 1.0),
}
for name in sys.argv[1:] or [n for n in fx.FIXTURES if n not in ("wedge", "gap", "mixed15")]:
    if os.path.exists(f"results/ref/{name}.json"): continue
    ghz = fx.FIXTURES[name][0]; lam = fx.shortest_wavelength(name)
    save, record, sols = dict(angles_deg=A), dict(name=name, ghz=ghz, levels=[]), []
    for div, layers in ((5, 8), (8, 12)):
        r = methods.ghost(fx.text(name, layers=layers, fixed=lam / div), ghz, A, threads=4, factorization="dense", basis_order=3)
        sols.append(r); record["levels"].append(dict(kind="ghost P3 graded", elements_per_wavelength=div, layers=layers, **r["info"]))
        for p in ("TE", "TM"): save[f"ghost_{div}_{layers}_{p}"] = r[p]
    if name in NYSTROM:
        outer, core, eps, mu = NYSTROM[name]
        nt.Problem.DIAGNOSTICS = False
        for order, depth in ((10, 8), (12, 12)):
            prob = nt.Problem(outer, core, ghz, eps, mu, order=order, depth=depth)
            r = {p: prob.solve(p, A)[1] for p in ("TE", "TM")}
            sols.append(r); record["levels"].append(dict(kind="nystrom", order=order, depth=depth, unknowns=2 * prob.n + prob.m))
            for p in ("TE", "TM"): save[f"nystrom_{order}_{depth}_{p}"] = r[p]
    record["uncertainty"] = {}
    for p in ("TE", "TM"):
        save["ref_" + p] = sols[1][p]
        record["uncertainty"][p] = max(methods.rel(s[p], sols[1][p]) for s in sols)
        record.setdefault("pairs", {})[p] = [methods.rel(s[p], sols[1][p]) for s in sols]
    np.savez_compressed(f"results/ref/{name}.npz", **save)
    json.dump(record, open(f"results/ref/{name}.json", "w"), indent=1, default=str)
    print(name, {p: "%.1e" % v for p, v in record["uncertainty"].items()}, record["pairs"], flush=True)
