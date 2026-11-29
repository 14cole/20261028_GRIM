import numpy as np, methods, fixtures
A = np.arange(0.0, 360.0, 2.0)
lam1 = fixtures.C0 / 2.5e9 / np.sqrt(3.2)
for layers in (0, 3):
    br = fixtures.graded_breaks(lam1 / 5, layers)
    text = fixtures.geo_text("wedge", pieces=dict(outer=br, core=br))
    prims = sum(1 for l in text.splitlines() if len(l.split()) == 4 and l[0] in "-0123456789")
    r = methods.ghost(text, 2.5, A, factorization="dense", basis_order=3)
    print("layers", layers, "primitives", prims, "panels", r["info"]["panels"], "unknowns", r["info"]["unknowns"])
r = methods.ghost(fixtures.geo_text("wedge", 20), 2.5, A, factorization="dense", basis_order=3); print("uniform 20ppw panels", r["info"]["panels"])
r = methods.ghost(fixtures.geo_text("wedge", 5), 2.5, A, factorization="dense", basis_order=3); print("uniform 5ppw panels", r["info"]["panels"])
