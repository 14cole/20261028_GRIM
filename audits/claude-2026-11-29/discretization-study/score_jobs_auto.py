"""Score the follow-up jobs against the references.  GRIM_ROOT=<0ebf027> python score_jobs_auto.py"""
import glob, json, os
import numpy as np
import methods
rows = []
for f in sorted(glob.glob("results/jobs_auto/*.json")):
    r = json.load(open(f)); case = r["case"]
    row = dict(case=case, method=r["method"], wall_s=r.get("wall_s"), peak_rss_mib=r.get("peak_rss_mib"), converged=r.get("converged"), failure=r.get("failure"))
    info = r.get("info") or {}
    row.update(degree=info.get("degree"), unknowns=info.get("unknowns"), hp_used=info.get("hp_used"), hp_reason=info.get("hp_reason"), backend=info.get("final_backend") or info.get("backend"),
               levels=[(l.get("degree") or (l.get("settings") or {}), l.get("nodes"), round(l.get("seconds") or 0, 1)) for l in r.get("levels", [])])
    if os.path.exists(f[:-5] + ".npz"):
        z = np.load(f[:-5] + ".npz")
        ref = np.load(f"results/ref/{case}.npz" if case.startswith("wedge") else f"results/mixed_ref/{case}.npz")
        step = len(ref["angles_deg"]) // len(z["angles_deg"])
        row["error"] = {p: methods.rel(z[p], ref["ref_" + p][::step]) for p in ("TE", "TM")}
    rows.append(row)
json.dump(rows, open("results/jobs_auto_summary.json", "w"), indent=1, default=str)
for r in rows:
    e = r.get("error")
    print("%-13s %-24s %8s s %8s MiB  err %s  P%s unk %s hp %s conv %s %s %s" % (r["case"], r["method"], r["wall_s"], r["peak_rss_mib"],
          ("%.1e/%.1e" % (e["TE"], e["TM"])) if e else "-", r["degree"], r["unknowns"], r["hp_used"], r["converged"], (r["failure"] or "")[:110], r["levels"] if len(str(r["levels"])) < 150 else ""))
