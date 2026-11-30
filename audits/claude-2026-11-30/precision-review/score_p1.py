"""Compare main with the patched tree.  python score_p1.py"""
import glob, json, os, statistics
import numpy as np
rel = lambda a, b: float(np.max(abs(a - b)) / np.max(abs(b)))
out = dict(graded=[], plain=[])
for c in ("steep_2.5_2", "steep_2.5_4", "steep_15_2", "steep_15_4", "mild_2.5_2", "mild_2.5_4", "mild_15_2", "mild_15_4"):
    row = dict(case=c)
    for tree in ("main", "patched"):
        p = f"results/p1b/{tree}__{c}"
        if os.path.exists(p + ".json"):
            j = json.load(open(p + ".json")); row[tree] = dict(solve_s=j["solve_s"], unknowns=j["unknowns"], quality_passed=j["quality_passed"], residual=j["residual"])
        else:
            row[tree] = dict(failed=open(p + ".fail").read().strip())
    if all(os.path.exists(f"results/p1b/{t}__{c}.npz") for t in ("main", "patched")):
        a, b = (np.load(f"results/p1b/{t}__{c}.npz") for t in ("main", "patched")); row["field_change"] = {p: rel(b[p], a[p]) for p in ("TE", "TM")}
    ghz = c.split("_")[1]
    if os.path.exists(f"results/p1b/patched__{c}.npz"):
        from pathlib import Path
        ref = np.load(Path(__file__).resolve().parents[2] / "claude-2026-11-29/discretization-study/results/ref" / f"wedge_{ghz}.npz"); z = np.load(f"results/p1b/patched__{c}.npz")
        step = len(ref["angles_deg"]) // 180; row["patched_error"] = {p: rel(z[p], ref["ref_" + p][::step]) for p in ("TE", "TM")}
    out["graded"].append(row)
for f in sorted(glob.glob("results/p1c/main__plain_*__1.json")):      # clean rerun of the ordinary cases, one process at a time
    c = os.path.basename(f)[len("main__"):-len("__1.json")]
    t = {tree: [json.load(open(g))["solve_s"] for g in sorted(glob.glob(f"results/p1c/{tree}__{c}__*.json"))] for tree in ("main", "patched")}
    a, b = (np.load(f"results/p1c/{tree}__{c}__1.npz") for tree in ("main", "patched"))
    out["plain"].append(dict(case=c, unknowns=json.load(open(f))["unknowns"], field_change={p: rel(b[p], a[p]) for p in ("TE", "TM")},
                             median_s={k: statistics.median(v) for k, v in t.items()}, min_s={k: min(v) for k, v in t.items()}, all_s=t,
                             time_ratio=statistics.median(t["patched"]) / statistics.median(t["main"]), min_time_ratio=min(t["patched"]) / min(t["main"])))
json.dump(out, open("results/p1_summary.json", "w"), indent=1)
for r in out["graded"]: print(r)
for r in out["plain"]: print(r["case"], r["unknowns"], {k: "%.1e" % v for k, v in r["field_change"].items()}, {k: round(v, 3) for k, v in r["median_s"].items()}, "ratio %.3f (min/min %.3f)" % (r["time_ratio"], r["min_time_ratio"]))
