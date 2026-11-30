"""One first-order solve on a chosen checkout, for the review of the P1 quadrature repair.
  GRIM_ROOT=<checkout> python p1_case.py <case> <out_prefix>
case:  steep_<ghz>_<layers>   wedge, edges graded with ratio 0.17 (the inputs that did not return on main)
       mild_<ghz>_<layers>    the same with ratio 0.5
       plain_<fixture>_<encoding>   an ordinary first-order run on a review fixture"""
import json, sys, time
t0 = time.perf_counter()
import numpy as np
import fx
from fx import methods, fixtures

case, prefix = sys.argv[1], sys.argv[2]
A = np.arange(0.0, 360.0, 2.0)
kind, a, b = case.split("_", 2)
if kind == "plain": a, b = case[6:].rsplit("_", 1)
if kind in ("steep", "mild"):
    ghz = float(a); lam1 = fixtures.C0 / (ghz * 1e9) / np.sqrt(3.2)
    br = fixtures.graded_breaks(lam1 / 5, int(b), 0.17 if kind == "steep" else 0.5)
    text = fixtures.geo_text("wedge", pieces=dict(outer=br, core=br))
else:
    ghz = fx.FIXTURES[a][0]
    text = fx.text(a, density=int(b[1:])) if b[0] == "w" else fx.text(a, count=int(b[1:]))
t = time.perf_counter()
r = methods.ghost(text, ghz, A, threads=2, factorization="dense", basis_order=1)
np.savez_compressed(prefix + ".npz", TE=r["TE"], TM=r["TM"])
json.dump(dict(r["info"], case=case, solve_s=time.perf_counter() - t, wall_s=time.perf_counter() - t0), open(prefix + ".json", "w"), indent=1, default=str)
print(case, "%.2f s" % (time.perf_counter() - t), r["info"]["unknowns"], r["info"]["quality_passed"])
