"""Score the sweeps in results/: wall, first field, publisher, peak RAM, per-polarization field agreement.
Publisher is inferred from the process-count timeline: a frequency completed while pool workers were alive was published
by a worker; one completed after the pool had drained was recomputed by the parent."""
import json, sys, numpy as np
from pathlib import Path
R = Path(__file__).parent / "results"
GROUPS = dict(ring=("ring_dense", ["ring_main", "ring_trim", "ring_decline", "ring_both", "ring_serial", "ring_dense"]),
              spiral=("spiral_dense", ["spiral_main", "spiral_both", "spiral_serial", "spiral_dense"]),
              control=("control_dense", ["control_main_w2", "control_main_w2b", "control_trim_w2", "control_both_w2", "control_main", "control_both", "control_dense"]))
def err(a, b): return float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
for group, (ref, names) in GROUPS.items():
    if not (R / (ref + ".npz")).exists(): continue
    F = np.load(R / (ref + ".npz")); print("\n==", group, "(reference", ref + ")")
    print("%-18s %-10s %8s %8s %9s  %-34s %s" % ("run", "mode", "wall s", "first s", "peak GiB", "publisher by frequency", "TE / TM vs reference, per frequency"))
    for n in names:
        p = R / (n + ".json")
        if not p.exists(): continue
        r = json.load(open(p)); fx = r.get("frequency_execution") or {}; done = r["completed"]
        tl = r["timeline"]; drained = None
        if fx.get("mode") == "parallel":                      # time the pool's worker processes disappeared
            seen = False
            for t, procs, *_ in tl:
                if procs >= 4: seen = True
                elif seen and procs <= 2 and drained is None: drained = t
        pub = ["%g:%s" % (f, "serial" if fx.get("mode") != "parallel" else ("worker" if drained is None or t <= drained + 2 else "parent")) for f, t, _ in done]
        G = np.load(R / (n + ".npz")); e = []
        for k in range(len(done)):
            sl = slice(180 * k, 180 * (k + 1)); e.append("%.1e/%.1e" % (err(G["TE"][sl], F["TE"][sl]), err(G["TM"][sl], F["TM"][sl])))
        wasted = "" if drained is None or all(":worker" in x for x in pub) else "  pool drained at %.0f s" % drained
        print("%-18s %-10s %8.1f %8.1f %9.2f  %-34s %s%s" % (n, fx.get("mode", "?") + ("/%d" % fx["workers"] if "workers" in fx else ""), r["wall_seconds"],
              min(t for _, t, _ in done), r["peak_tree_rss_mib"] / 1024, " ".join(pub), " ".join(e), wasted))
        q = r.get("quality_gate"); 
        if q is not None and not (q.get("passed") if isinstance(q, dict) else q): print("   QUALITY GATE:", q)
