"""One Test 1 job in a fresh process (run under tree.py).
  python t1_job.py fixed <GHz> <lambda divisor> <layers> <face outer> <face inner> <out>   shipping solver, fixed third order
  python t1_job.py uniform <GHz> <points per wavelength> <out>                              shipping solver, fixed third order, uniform
  python t1_job.py auto <GHz> <standard|1e-3|1e-4> <out>                                    shipping Automatic, certified"""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "precision-review")]
import fx, routes
from fx import methods
import t1_fixture as h
A = np.arange(0.0, 360.0, 2.0); kind, ghz, out = sys.argv[1], float(sys.argv[2]), sys.argv[-1]; rec = dict(argv=sys.argv[1:]); f = None
try:
    if kind in ("fixed", "uniform"):
        text = h.text(fixed=h.shortest_wavelength(ghz) / float(sys.argv[3]), layers=int(sys.argv[4]), face=(int(sys.argv[5]), int(sys.argv[6]))) if kind == "fixed" else h.text(density=int(sys.argv[3]))
        r = methods.ghost(text, ghz, A, threads=2, factorization="dense", basis_order=3); f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"], published=True)
    elif sys.argv[3] == "standard":
        r = methods.ghost(h.text(), ghz, A, threads=2, certified=True); f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"], published=True)
    else:
        f, info, pairs = routes.run("S", h.text(), ghz, A, float(sys.argv[3]))
        rec.update(published=True, degree=info["published_degree"], unknowns=info["published_unknowns"], hp_used=info["hp_used"], solves=info["solves"], change=pairs[-1]["change"] if pairs else None)
except Exception as exc:
    rec.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:200])
np.savez(out + ".npz", **(f or {})); rec["inner_wall_s"] = time.perf_counter() - t0
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, "published" if rec.get("published") else "REFUSED " + rec.get("refusal", ""), "%.1f s" % rec["inner_wall_s"])
