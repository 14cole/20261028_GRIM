"""Score every complete job against the independent reference.  GRIM_ROOT=<0ebf027> python score_jobs.py"""
import glob, json
import numpy as np
import methods
rows = []
for f in sorted(glob.glob("results/jobs/*.json")):
    r = json.load(open(f)); z = np.load(f[:-5] + ".npz"); ref = np.load(f"results/ref/wedge_{r['ghz']:g}.npz")
    idx = np.searchsorted(ref["angles_deg"], z["angles_deg"])
    rows.append(dict(method=r["method"], ghz=r["ghz"], target=r["target"], wall_s=r["wall_s"], peak_rss_mib=r["peak_rss_mib"], converged=r["converged"],
                     error={p: methods.rel(z[p], ref["ref_" + p][idx]) for p in ("TE", "TM")},
                     rms_error={p: methods.rms(z[p], ref["ref_" + p][idx]) for p in ("TE", "TM")},
                     levels=[(l.get("unknowns"), round(l["seconds"], 2)) for l in r["levels"]]))
rows.sort(key=lambda r: (r["ghz"], r["target"] < 5e-4, r["wall_s"]))
json.dump(rows, open("results/jobs_summary.json", "w"), indent=1)
for r in rows:
    print("| %g | %g | %s | %.2f | %.0f | %.1e | %.1e | %d | %s |" % (r["ghz"], r["target"], r["method"], r["wall_s"], r["peak_rss_mib"], r["error"]["TE"], r["error"]["TM"],
          len(r["levels"]), r["levels"][-1][0]))
