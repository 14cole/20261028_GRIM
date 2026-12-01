"""Cost of the frame on ordinary thin-gap pairs.  GRIM_ROOT=<tree> python batch_cost.py <out.json>
2000 well-separated-in-height parallel and diverging face pairs (h/L 0.005..0.04, far above the selector), one call, 5 repeats after a warm-up."""
import sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.join(os.environ["GRIM_ROOT"], "tools", "GHOST"))
from ghost_backend.twod.assembly import thin_gap as tg
rng = np.random.default_rng(7); n = 2000; L = 1e-2
ang = rng.uniform(0, 2 * np.pi, n); c = rng.uniform(-1, 1, (n, 2)); t = np.c_[np.cos(ang), np.sin(ang)]; nrm = np.c_[t[:, 1], -t[:, 0]]
s0 = c; s1 = c + L * t; h = rng.uniform(.005, .04, n) * L; tilt = rng.uniform(0, .02, n); ratio = rng.uniform(.3, 1, n); off = rng.uniform(-.2, .5, n)
t2 = t - tilt[:, None] * nrm; t2 /= np.hypot(*t2.T)[:, None]; o0 = c + off[:, None] * L * t + h[:, None] * nrm * -1; o1 = o0 + (ratio * L)[:, None] * t2; on = np.c_[t2[:, 1], -t2[:, 0]]
gap = h; q = tg.qualifies(o0, o1, s0, s1, gap); rec = dict(pairs=n, qualify=int(q.sum()), seconds=[])
for k in (300.0, 300.0 * (1 - .1j)):
    for rep in range(6):
        t0 = time.perf_counter(); r = tg.thin_gap_moments((o0, o1, on), (s0, s1, nrm), k, True); dt = time.perf_counter() - t0
        if rep: rec["seconds"].append(dt)
    rec["sum_%s" % ("lossy" if np.imag(k) else "real")] = [float(abs(r).sum()), float(np.abs(r).max())]
np.save(sys.argv[1].replace(".json", ".npy"), r); rec["median"] = float(np.median(rec["seconds"])); json.dump(rec, open(sys.argv[1], "w"), indent=1); print(sys.argv[1], rec["qualify"], "median %.3f" % rec["median"], "range %.3f-%.3f" % (min(rec["seconds"]), max(rec["seconds"])))
