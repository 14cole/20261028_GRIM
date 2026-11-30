"""Conductor Nyström at an exact interior resonance: rectangle 0.10 x 0.06 m, interior Dirichlet mode (1,1) at
2.9134 GHz.  Plain direct equations against a combined-field equation (TM) and against the same equations with
interior extinction rows (least squares).  GRIM_ROOT=<0ebf027> python resonance.py -> results/resonance.json"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
from fx import methods, fixtures
import nystrom_pec

A = np.arange(0.0, 360.0, 2.0); a, b = 0.10, 0.06; rect = fixtures.rectangle(a, b, (0.0, 0.0))
f11 = fixtures.C0 / 2 * np.sqrt(1 / a**2 + 1 / b**2) / 1e9
fx.FIXTURES["rect"] = (f11, [("r", 2, 0, 0, fx.loop(rect))], {}, 1.0); rows = []
for ghz in (f11 * (1 - 1e-3), f11 * (1 - 1e-5), f11, f11 * (1 + 1e-5), f11 * (1 + 1e-3)):
    fx.FIXTURES["rect"] = (ghz,) + fx.FIXTURES["rect"][1:]; lam = fx.shortest_wavelength("rect")
    refs = [methods.ghost(fx.text("rect", layers=L, fixed=lam / dv), ghz, A, threads=4, factorization="dense", basis_order=3) for dv, L in ((8, 12), (5, 8))]
    unc = {p: methods.rel(refs[1][p], refs[0][p]) for p in ("TE", "TM")}
    nb = nystrom_pec.Bodies([rect], ghz, 8, 10, 0.5)
    for pol in ("TE", "TM"):
        for method in ("plain", "chief") + (("cfie",) if pol == "TM" else ()):
            F, ext, sec = nb.solve(pol, A, method)
            rows.append(dict(ghz=ghz, offset=ghz / f11 - 1, pol=pol, method=method, error=methods.rel(F, refs[0][pol]), reference_uncertainty=unc[pol], condition=nb.cond, extinction=float(ext.max()), unknowns=len(nb.z)))
            print("%.6f %+.0e %s %-5s err %.2e (ref unc %.1e) cond %.1e ext %.1e" % (ghz, ghz / f11 - 1, pol, method, rows[-1]["error"], unc[pol], nb.cond, ext.max()), flush=True)
json.dump(rows, open("results/resonance.json", "w"), indent=1)
