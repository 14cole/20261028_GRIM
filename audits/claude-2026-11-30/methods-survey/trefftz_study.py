"""Least-squares Trefftz on conductors: accuracy, cost and whether its held-out boundary residual tracks the
true error.  GRIM_ROOT=<0ebf027> python trefftz_study.py -> results/trefftz.json"""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
from fx import methods
import trefftz
A = np.arange(0.0, 360.0, 2.0); rows = []
z = np.load("../precision-review/results/ref/notch.npz"); zt = np.load("../controller-review/results/twin_fields.npz")
for name, polys, ghz, ref in (("notch", [fx.NOTCH], 3.0, {p: z["ref_" + p] for p in ("TE", "TM")}), ("twin", [fx.TWIN_A, fx.TWIN_B], 4.4, {p: zt[f"ref_4.4_{p}"] for p in ("TE", "TM")})):
    lam = trefftz.C0 / ghz / 1e9
    for n_pole, off, ppw in ((20, (lam / 10, lam / 5), 30), (30, (lam / 10, lam / 5), 30), (45, (lam / 16, lam / 8, lam / 4), 50), (60, (lam / 16, lam / 8, lam / 4), 50), (90, (lam / 24, lam / 12, lam / 6, lam / 3), 70)):
        t0 = time.perf_counter(); pr = trefftz.Conductor(polys, ghz, n_pole=n_pole, n_multi=2, offsets=off, per_wavelength=ppw)
        for pol in ("TM", "TE"):
            F, rf, rc = pr.solve(pol, A, 0.0); F = -4j * F
            rows.append(dict(fixture=name, pol=pol, n_pole=n_pole, unknowns=pr.info["unknowns"], rows=pr.info["rows"], error=methods.rel(F, ref[pol]), residual_fit=float(rf.max()),
                             residual_heldout=float(rc.max()), seconds=time.perf_counter() - t0))
            print(name, pol, n_pole, pr.info["unknowns"], "err %.2e  held-out residual %.1e  %.1f s" % (rows[-1]["error"], rc.max(), rows[-1]["seconds"]), flush=True)
        json.dump(rows, open("results/trefftz.json", "w"), indent=1)
