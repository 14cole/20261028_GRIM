"""Tabulate every run against same-mesh Dense.  python score.py > results/score.txt"""
import glob, json, os
import numpy as np
names = ["refuse18", "refuse24", "coated", "pec8k", "pec16k", "pec16k_6g", "pec16k_4g", "strip", "strip_p30", "strip_m30", "chevron", "pec8k_low", "diel12k"]
print("%-10s %-10s %-9s %7s %7s %9s %9s %10s %9s %6s  %s" % ("fixture", "mode", "outcome", "wall s", "GiB", "TE err", "TM err", "cond", "resid", "gate", "message"))
for n in names:
    refp = "results/%s_dense.npz" % ("pec16k" if n.startswith("pec16k_") else n); ref = np.load(refp) if os.path.exists(refp) else None
    modes = [os.path.basename(p)[len(n) + 1:-5] for p in glob.glob("results/%s_*.json" % n) if not os.path.basename(p)[len(n) + 1:].startswith(("6g", "4g", "low", "p30", "m30"))]
    for m in sorted(modes, key=lambda x: (x != "dense", x != "stock", x != "regroup30", x)):
        r = json.load(open("results/%s_%s.json" % (n, m))); mm = json.load(open("results/m_%s_%s.json" % (n, m))); p = "results/%s_%s.npz" % (n, m)
        e = [float(np.max(np.abs(np.load(p)[c] - ref[c])) / np.max(np.abs(ref[c]))) for c in ("TE", "TM")] if os.path.exists(p) and ref is not None else [float("nan")] * 2
        print("%-10s %-10s %-9s %7.0f %7.2f %9.1e %9.1e %10.3g %9.1e %6s  %s" % (n, m, r["outcome"], mm["wall_seconds"], mm["peak_tree_rss_gib"], e[0], e[1], r.get("condition_est_max") or float("nan"),
            r.get("residual_norm_max") or float("nan"), r.get("quality_gate"), (r.get("linear_backend") or "") + " " + (r.get("message") or "")[:75]))
    print()
