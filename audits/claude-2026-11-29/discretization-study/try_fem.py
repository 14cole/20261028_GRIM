import sys, numpy as np, methods, fixtures, fem
sys.path.insert(0, "vendor"); import analytic_cylinder as ac
A = np.arange(0.0, 360.0, 2.0)
outer, core, eps, mu = fixtures.get("cylinder", 360)
exact = {p: ac.stored_amplitude(p, 2.5, A, 0.050, 0.040, eps, mu, (0.012, -0.007)) for p in ("TE", "TM")}
for ppw in (8, 12, 18):
    r = fem.solve(outer, core, 2.5, eps, mu, A, ppw=ppw)
    print("ppw", ppw, "dofs", r["info"]["dofs"], "wall %.1f" % r["info"]["wall_s"], {p: "%.2e" % methods.rel(r[p], exact[p]) for p in ("TE", "TM")},
          "ratio", {p: np.round(np.mean(r[p] / exact[p]), 4) for p in ("TE", "TM")}, flush=True)
