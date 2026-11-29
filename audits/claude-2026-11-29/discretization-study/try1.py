import numpy as np, methods, fixtures
A = np.arange(0.0, 360.0, 2.0)
g = {}
for p, d in ((1, 20), (2, 20), (3, 20), (3, 40)):
    r = methods.ghost(fixtures.geo_text("wedge", d), 2.5, A, factorization="dense", basis_order=p); g[p, d] = r
    print("ghost P%d %dppw" % (p, d), r["info"]["unknowns"], round(r["info"]["wall_s"], 1), "s")
ny = {}
for o, dp in ((4, 1), (6, 2), (8, 3), (10, 4)):
    r = methods.nystrom("wedge", 2.5, A, order=o, depth=dp); ny[o, dp] = r
    print("nystrom", o, dp, r["info"]["unknowns"], round(r["info"]["wall_s"], 1), "s cond %.1e" % r["info"]["condition"]["TE"])
for pol in ("TE", "TM"):
    ref = ny[10, 4][pol]
    print(pol, "ghost vs ny(10,4):", {k: "%.1e" % methods.rel(v[pol], ref) for k, v in g.items()})
    print(pol, "nystrom vs ny(10,4):", {k: "%.1e" % methods.rel(v[pol], ref) for k, v in ny.items()})
    print(pol, "ghost P3/40 vs P3/20: %.1e" % methods.rel(g[3, 20][pol], g[3, 40][pol]))
