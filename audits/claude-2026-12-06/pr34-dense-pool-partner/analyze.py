"""Pairwise comparison of sweep runs.  python analyze.py <runs dir> <base id> <pr id> [...more pairs]
Prints one block per pair: scheduling, per-frequency outcome, fields, RAM, time."""
import csv, gzip, json, sys
from pathlib import Path
import numpy as np
runs = Path(sys.argv[1])
def load(i):
    d = runs / i
    ev = [json.loads(x) for x in open(d / "run.events.jsonl")]
    rss = d / "run.rss.csv"; op = gzip.open if not rss.exists() else open
    rss = rss if rss.exists() else d / "run.rss.csv.gz"
    rows = [r for r in csv.reader(op(rss, "rt")) if r and r[0][0].isdigit()]
    return dict(ev=ev, js=json.load(open(d / "run.json")), launch=json.load(open(d / "run.launch.json")),
                npz=np.load(d / "run.npz") if (d / "run.npz").exists() else None, peak_tree=max(int(r[2]) for r in rows) / 1024**3)
def sched(r):
    out, running, events = [], set(), sorted(r["ev"], key=lambda e: e["t"])
    for e in events:
        if e["event"] == "submit": out.append((e["frequency"], len(running), round(e["memory_gib"], 4))); running.add(e["frequency"])
        if e["event"] == "frequency_done": running.discard(e["frequency"])
    return out
for b_id, p_id in zip(sys.argv[2::2], sys.argv[3::2]):
    b, p = load(b_id), load(p_id); print(f"\n=== {b_id}  vs  {p_id}")
    print("outcome", b["js"]["outcome"], p["js"]["outcome"], "| return codes", b["launch"]["returncode"], p["launch"]["returncode"])
    fb, fp = b["js"].get("frequency_execution") or {}, p["js"].get("frequency_execution") or {}
    for k in ("mode", "workers", "maximum_active_workers", "units_deferred_for_memory", "units_lost_to_worker_failure", "units_deferred_for_scratch"):
        print(f"  {k}: {fb.get(k)} | {fp.get(k)}", "" if fb.get(k) == fp.get(k) else "  <-- DIFFERENT")
    print(f"  peak_reserved_gib: {fb.get('peak_reserved_gib'):.3f} | {fp.get('peak_reserved_gib'):.3f}   grant {b['js']['budget']}")
    sb, sp = sched(b), sched(p)
    print("  submission order same:", [x[0] for x in sb] == [x[0] for x in sp], "| running-at-submit same:", [x[1] for x in sb] == [x[1] for x in sp])
    print("  bookings base:", [(x[0], x[2]) for x in sb]); print("  bookings PR:  ", [(x[0], x[2]) for x in sp])
    db = {e["frequency"]: e for e in b["ev"] if e["event"] == "frequency_done"}; dp = {e["frequency"]: e for e in p["ev"] if e["event"] == "frequency_done"}
    print("  f | panels | backend | gate | operators calls b/p | assembly s b/p | worker peak RSS GiB b/p | done at s b/p | max rel field diff TE, TM")
    worst = 0.0
    for f in sorted(db):
        x, y = db[f], dp.get(f, {})
        same = all(x.get(k) == y.get(k) for k in ("panel_count", "linear_backend", "polynomial_degree", "quality_gate_passed", "warnings", "mesh_convergence_certified", "adaptive_steps", "dense_mesh_rejections"))
        diffs = []
        for pol in ("TE", "TM"):
            u, v = b["npz"][f"{pol}_{f:g}"], p["npz"][f"{pol}_{f:g}"]
            diffs.append(float(np.abs(u - v).max() / np.abs(u).max()) if u.shape == v.shape and u.size else float("nan"))
        worst = max(worst, *diffs)
        oc = lambda e: (e.get("stage_calls") or {}).get("operators"); os_ = lambda e: (e.get("stage_seconds") or {}).get("operators")
        rs = lambda e: (e.get("worker_peak_rss") or 0) / 1024**3
        print(f"  {f:5g} | {x.get('panel_count')} | {x.get('linear_backend')} | {x.get('quality_gate_passed')} | {oc(x)}/{oc(y)} | {os_(x)}/{os_(y)} | {rs(x):.2f}/{rs(y):.2f} | {x['t']:.0f}/{y.get('t', float('nan')):.0f} | {diffs[0]:.1e}, {diffs[1]:.1e}" + ("" if same else "   <-- OUTCOME DIFFERENT"))
    counts = set(b["js"].get("field_counts", {}).values()) | set(p["js"].get("field_counts", {}).values())
    tb, tp = sorted(e["t"] for e in db.values()), sorted(e["t"] for e in dp.values())
    print(f"  fields: worst rel diff {worst:.2e}; angles per channel {counts}")
    print(f"  RAM: process-tree peak {b['peak_tree']:.2f} | {p['peak_tree']:.2f} GiB (grant {b['js']['budget']})")
    print(f"  time: first field {tb[0]:.0f} | {tp[0]:.0f} s; last field {tb[-1]:.0f} | {tp[-1]:.0f} s; wall {b['js']['wall_seconds']:.0f} | {p['js']['wall_seconds']:.0f} s")
