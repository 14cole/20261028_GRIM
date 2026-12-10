import json, glob, numpy as np, os
from score import *
rows = []
ref = np.load("results/cost/ref_fin20_p3_w40.npz"); alt = np.load("results/cost/ref_fin20_p1_w160.npz") if os.path.exists("results/cost/ref_fin20_p1_w160.npz") else None
if alt is not None: print("reference uncertainty (P3@40 vs P1@160):", {p: "%.1e" % epeak(alt[p][0], ref[p][0]) for p in ("VV", "HH")})
for f in sorted(glob.glob("results/cost/[fc]*.json")):
    j = json.load(open(f)); name = os.path.basename(f)[:-5]
    if not j.get("ok"): print(name, "FAILED", j.get("message", "")[:200]); continue
    d = np.load(f[:-5] + ".npz")
    if name.startswith("fin20"): e = max(epeak(d[p][0], ref[p][0]) for p in ("VV", "HH"))
    else: e = max(epeak(d[p][0], analytic(POL[p], 10.0, 0.040, 0.030, 3.0 - 0.2j)) for p in ("VV", "HH"))
    kl = [w for w in (j.get("warnings") or []) if "long panels" in w]
    rows.append(dict(case=name, order=j["degree"], panels=j["panels"], unknowns=max(j["lu_sizes"]), wall=j["complete_wall_s"], rss=j["peak_rss_mb"], err=e, long_panel_warning=bool(kl), gate=j["gate"]))
for r in sorted(rows, key=lambda r: (r["case"][:5], r["wall"])):
    print("{case:22s} P{order} panels {panels:5d} n {unknowns:6d} wall {wall:7.1f}s rss {rss:7.0f}MB err {err:.1e} {w}".format(w="|k|L>3 warned" if r["long_panel_warning"] else "", **r))
json.dump(rows, open("results/q3_cost.json", "w"), indent=1)
