"""python show.py <result.json> ...  — one compact block per run."""
import json, sys
for f in sys.argv[1:]:
    r = json.load(open(f)); m = {}
    try: m = json.load(open(f.replace("results/", "results/m_")))
    except Exception: pass
    print("==", f, "| wall", round(m.get("wall_seconds", 0), 1), "s | peak", round(m.get("peak_tree_rss_gib", 0), 2), "GiB")
    for k in ("outcome", "error", "quality_gate", "condition", "residual", "linear_backend", "panel_count", "polynomial_degree", "mesh_convergence_certified", "mesh_convergence", "regrouped_orderings"):
        if r.get(k) is not None: print("  ", k, str(r[k])[:300])
    for s in r.get("steps") or []: print("   step", {k: str(v)[:140] for k, v in s.items() if k not in ("selection",)})
    for e in r.get("regroup_events") or []: print("   regroup", {k: str(v)[:160] for k, v in e.items()})
    for fa in (r.get("diagnostics") or {}).get("adaptive_failures", []):
        print("   failed path: coarsening", fa.get("initial_coarsening"), fa.get("transition"))
        for s in fa.get("steps", []): print("      ", {k: str(v)[:110] for k, v in s.items()})
    if r.get("outcome") == "raised": print("   message", str(r.get("message"))[:300])
