"""Attempt lists of certified runs.  python attempts.py <result.json> ...   Prints every solve attempt (failed ones included) with its backend and seconds."""
import json, sys
def rows(r):
    out = []
    for fa in (r.get("diagnostics") or {}).get("adaptive_failures", []):
        for s in fa.get("steps", []): out.append((fa.get("initial_coarsening"), s))
    for s in (r.get("adaptive") or {}).get("steps", []): out.append(((r.get("adaptive") or {}).get("initial_coarsening"), s))
    return out
for f in sys.argv[1:]:
    r = json.load(open(f)); print("==", f, "|", r["outcome"], "| condition", r.get("condition_est_max"), "| residual", r.get("residual_norm_max"), "| regroup events", len(r.get("regroup_events", [])))
    for c, s in rows(r):
        failed = [x["backend"] for x in s.get("failed_backends") or []]
        print("   coarsening %s P%s unknowns %s: %s%s, %.0f s%s" % (c, s.get("polynomial_degree"), s.get("nodes"), s.get("backend"), " FAILED" if s.get("status") == "failed" else "",
              s.get("seconds") or 0, (" (after failed: %s)" % ", ".join(failed)) if failed else ""))
