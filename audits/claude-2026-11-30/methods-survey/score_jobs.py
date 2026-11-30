"""Score the complete jobs.  python score_jobs.py -> results/jobs_scored.json
Reference per case: the finest Nyström job (order 16, depth 20); its uncertainty is the distance to the next
finest (12, 16) and, at 3 and 4.4 GHz, to the independent shipping-solver references used in earlier reviews."""
import glob, json, os
import numpy as np
rel = lambda a, b: float(np.max(abs(a - b)) / np.max(abs(b)))
z3 = np.load("../precision-review/results/ref/notch.npz"); zt = np.load("../controller-review/results/twin_fields.npz")
GH = {("notch", "3"): {p: z3["ref_" + p] for p in ("TE", "TM")}, ("twin", "4.4"): {p: zt[f"ref_4.4_{p}"] for p in ("TE", "TM")}}
rows = []
for case in (("notch", "3"), ("twin", "4.4"), ("notch", "15"), ("twin", "15")):
    tag = "_".join(case); ref = np.load(f"results/jobs/nystrom_{tag}_16_20.npz"); nxt = np.load(f"results/jobs/nystrom_{tag}_12_16.npz")
    unc = {p: rel(nxt[p], ref[p]) for p in ("TE", "TM")}
    cross = {p: rel(GH[case][p], ref[p]) for p in ("TE", "TM")} if case in GH else None
    print(tag, "reference: Nyström self %s" % {p: "%.1e" % v for p, v in unc.items()}, "vs shipping-solver reference %s" % ({p: "%.1e" % v for p, v in cross.items()} if cross else "none"))
    for f in sorted(glob.glob(f"results/jobs/*_{tag}_*.json")):
        r = json.load(open(f)); name = os.path.basename(f)[:-5]; row = dict(job=name, case=tag, wall_s=r["wall_s"], peak_rss_mib=r["peak_rss_mib"], published=r["published"], unknowns=r.get("unknowns"), degree=r.get("degree"), refusal=r.get("refusal"))
        if r["published"]:
            g = np.load(f[:-5] + ".npz"); row["error"] = {p: rel(g[p], ref[p]) for p in ("TE", "TM")}
        rows.append(row)
        e = row.get("error")
        print("  %-30s %-9s unk %-6s %7.1f s %6.0f MiB  %s" % (name, "published" if r["published"] else "refused", row["unknowns"], r["wall_s"], r["peak_rss_mib"], ("TE %.1e TM %.1e" % (e["TE"], e["TM"])) if e else (r.get("refusal") or "")[:70]))
json.dump(rows, open("results/jobs_scored.json", "w"), indent=1)
# cross-method check on the confirmed wrong publication (twin 4.4 GHz, 20 ppw, P2/P3 route)
ny = np.load("results/jobs/nystrom_twin_4.4_6_6.npz"); ref = np.load("results/jobs/nystrom_twin_4.4_16_20.npz")
for key in ("B1.0_4.4_20", "A1.0_4.4_20"):
    print("cross-method:", key, {p: "Galerkin-vs-Nystrom(6,6) %.2e, true Galerkin error %.2e, true Nystrom(6,6) error %.2e" % (rel(zt[f"{key}_{p}"], ny[p]), rel(zt[f"{key}_{p}"], ref[p]), rel(ny[p], ref[p])) for p in ("TE", "TM")})
