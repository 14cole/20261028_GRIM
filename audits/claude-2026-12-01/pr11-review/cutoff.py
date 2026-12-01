"""The electrical-length decision, in process, with the message.  GRIM_ROOT=<pr11> python cutoff.py"""
import sys, os, time, collections
import numpy as np
sys.path.insert(0, os.path.join(os.environ["GRIM_ROOT"], "tools", "GHOST"))
from ghost_backend.twod.assembly import thin_gap as tg
from ghost_backend.twod.assembly.native import near as native
fx = np.load("results/fixtures2.npz"); idx = np.flatnonzero(fx["family"] == "cutoff"); bad = 0; rows = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for kern in ("native", "numpy"):
    native.ENABLED = kern == "native"
    for i in idx:
        t0 = time.perf_counter(); msg = ""
        try: tg.thin_gap_moments((fx["o0"][i][None], fx["o1"][i][None], fx["on"][i][None]), (fx["s0"][i][None], fx["s1"][i][None], fx["sn"][i][None]), complex(fx["k"][i]), bool(fx["deriv_obs"][i]))
        except FloatingPointError as exc: msg = str(exc)
        dt = time.perf_counter() - t0; refused = "requires |k|L" in msg; other = bool(msg) and not refused; r = rows[kern, float(fx["delta"][i])]
        r[0] += 1; r[1] += refused; r[2] += bool(fx["expect_refuse"][i]); r[3] = max(r[3], dt)
        if refused != bool(fx["expect_refuse"][i]) or other: bad += 1; print("MISMATCH", kern, i, fx["delta"][i], complex(fx["k"][i]), msg[:120])
for (kern, d), r in sorted(rows.items()): print(f"{kern} d {d:+.3e}: pairs {r[0]}, refused on length {r[1]}, expected {r[2]}, slowest {r[3]:.3f} s")
print("mismatches", bad)
# batch: one over-limit pair among in-range pairs refuses the whole call and names that pair
m = np.flatnonzero((fx["family"] == "cutoff") & (fx["lossy"] == 0) & (fx["deriv_obs"] == True))
