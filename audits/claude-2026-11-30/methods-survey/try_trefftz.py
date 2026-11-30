import sys, json, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
from fx import methods
import trefftz
A = np.arange(0.0, 360.0, 2.0)
z = np.load("../precision-review/results/ref/notch.npz"); ref = {p: z["ref_" + p] for p in ("TE", "TM")}
lam = 0.0999
for n_pole, off, nm, ppw in ((30, (lam/10, lam/5), 2, 30), (45, (lam/16, lam/8, lam/4), 2, 50), (60, (lam/16, lam/8, lam/4), 2, 50)):
    t0 = time.perf_counter(); pr = trefftz.Conductor([fx.NOTCH], 3.0, n_pole=n_pole, n_multi=nm, offsets=off, per_wavelength=ppw)
    for pol, cp in (("TM", 0.0), ("TE", 0.5), ("TE", 1.0), ("TE", 1.5)):
        F, rf, rc = pr.solve(pol, A, cp)
        alpha = np.vdot(F, ref[pol]) / np.vdot(F, F)          # one complex normalisation constant
        print(n_pole, pol, cp, "unknowns", pr.info["unknowns"], "rows", pr.info["rows"], "alpha %.6f%+.6fj" % (alpha.real, alpha.imag), "err %.2e" % methods.rel(alpha * F, ref[pol]),
              "res fit %.1e chk %.1e" % (rf.max(), rc.max()), "coef %.1e" % pr.info["coef_norm"], "%.2f s" % (time.perf_counter() - t0), flush=True)
