"""python compare_factor_cases.py results/factor_main results/factor_cand"""
import json, sys
import numpy as np
a, b = sys.argv[1:3]
ra, rb = json.load(open(a + ".json")), json.load(open(b + ".json"))
xa, xb = np.load(a + ".npz"), np.load(b + ".npz")
assert set(ra) == set(rb) and set(xa.files) == set(xb.files)
different = [k for k in xa.files if not np.array_equal(xa[k], xb[k], equal_nan=True)]
outcomes = [k for k in ra if ra[k].get("outcome") != rb[k].get("outcome") or ra[k].get("construction") != rb[k].get("construction")]
events = [k for k in ra if {x: y for x, y in ra[k].get("event", {}).items() if "second" not in x and "time" not in x}
          != {x: y for x, y in rb[k].get("event", {}).items() if "second" not in x and "time" not in x}]
refined = sum(1 for k in ra if ra[k].get("event", {}).get("refinement_steps", 0) or ra[k].get("event", {}).get("max_refinement_steps", 0))
print("cases", len(ra), "arrays", len(xa.files), "returned", sum(r.get("outcome") == "returned" for r in ra.values()),
      "raised", sum(str(r.get("outcome", "")).startswith("raised") for r in ra.values()))
print("arrays differing:", different[:10], "| outcomes differing:", outcomes[:10], "| event counters differing:", events[:10])
mutated = [k for k in rb if rb[k].get("rhs_unchanged") is False]
print("rhs mutated by solve (candidate):", mutated[:5])
rows = sorted(((ra[k]["traced_peak_mib"], rb[k]["traced_peak_mib"], k) for k in ra if "traced_peak_mib" in ra[k]), reverse=True)[:6]
for m, c, k in rows:
    print(f"  traced peak {m:8.2f} -> {c:8.2f} MiB  {k}")
json.dump(dict(cases=len(ra), arrays=len(xa.files), arrays_differing=different, outcomes_differing=outcomes, events_differing=events,
               raised={k: ra[k]["outcome"] for k in ra if str(ra[k].get("outcome", "")).startswith("raised")},
               traced_peak_mib={k: [ra[k]["traced_peak_mib"], rb[k]["traced_peak_mib"]] for k in ra if "traced_peak_mib" in ra[k]}),
          open("results/factor_comparison.json", "w"), indent=1)
