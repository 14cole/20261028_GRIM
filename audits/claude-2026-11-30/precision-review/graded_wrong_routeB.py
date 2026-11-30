"""Every graded input that shipping published wrong in the grading sweeps, through route B at the same target.
GRIM_ROOT=<0ebf027> python graded_wrong_routeB.py -> results/graded_wrong_routeB.json"""
import json
import numpy as np
import fx, routes, score
from fx import methods
A = np.arange(0.0, 360.0, 2.0); out = []
rows = [json.loads(l) for f in ("results/sweep_grading.jsonl", "results/sweep_grading_patched.jsonl") for l in open(f)]
for r in rows:
    if not r.get("published") or max(r["error"][p] - r["reference_uncertainty"][p] for p in r["error"]) <= r["target"]: continue
    name = r["fixture"]; ref, unc = score.reference(name)
    row = dict(fixture=name, ratio=r["ratio"], layers=r["layers"], target=r["target"], all_sides_pass=r["all_sides_pass"], majority_pass=r["majority_pass"], shipping_error=r["error"])
    try:
        f, info, pairs = routes.run("B", fx.text(name, layers=r["layers"], ratio=r["ratio"]), fx.FIXTURES[name][0], A, r["target"])
        e = {p: methods.rel(f[p], ref[p]) for p in f}
        row.update(published=True, error=e, outcome="wrong" if max(e[p] - unc[p] for p in e) > r["target"] else "correct" if max(e[p] + unc[p] for p in e) <= r["target"] else "undecided")
    except Exception as exc:
        row.update(published=False, outcome="refused", refusal=type(exc).__name__ + ": " + str(exc)[:120])
    out.append(row); print(name, r["ratio"], r["layers"], r["target"], "all", r["all_sides_pass"], "maj", r["majority_pass"], "S %.2e" % max(r["error"].values()), "B", row["outcome"], "%.2e" % max(row["error"].values()) if row.get("error") else row.get("refusal", "")[:60], flush=True)
json.dump(out, open("results/graded_wrong_routeB.json", "w"), indent=1)
