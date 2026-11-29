import numpy as np, methods, fixtures
A = np.arange(0.0, 360.0, 2.0)
ny = {}
for o, dp in ((10, 4), (10, 6), (10, 8), (12, 10), (12, 14)):
    r = methods.nystrom("wedge", 2.5, A, order=o, depth=dp); ny[o, dp] = r
    print("nystrom", o, dp, r["info"]["unknowns"], round(r["info"]["wall_s"], 1), "s cond %.1e" % r["info"]["condition"]["TE"], flush=True)
g = {}
for p, d in ((3, 40), (3, 80), (3, 160)):
    r = methods.ghost(fixtures.geo_text("wedge", d), 2.5, A, factorization="dense", basis_order=p, threads=2); g[p, d] = r
    print("ghost", p, d, r["info"]["unknowns"], round(r["info"]["wall_s"], 1), flush=True)
for pol in ("TE", "TM"):
    ref = ny[12, 14][pol]
    print(pol, "nystrom vs (12,14):", {k: "%.1e" % methods.rel(v[pol], ref) for k, v in ny.items()})
    print(pol, "ghost vs (12,14):", {k: "%.1e" % methods.rel(v[pol], ref) for k, v in g.items()})
