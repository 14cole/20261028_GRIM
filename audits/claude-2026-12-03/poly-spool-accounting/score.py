"""Tabulate the material runs.  python score.py > results/score.txt"""
import glob, json, os
import numpy as np
def load(p): return json.load(open(p + ".json")), (np.load(p + ".npz") if os.path.exists(p + ".npz") else None)
def err(f, ref): return max(float(np.max(np.abs(f[c] - ref[c])) / np.max(np.abs(ref[c]))) for c in ("TE", "TM")) if f is not None else None
def line(name, ref, same=None):
    r, f = load(name); acts = [e.get("action") for g in r.get("polynomial_pair", []) for e in g]
    reasons = [(e.get("reason") or "")[:70] for g in r.get("polynomial_pair", []) for e in g if e.get("reason")]
    phantom = [e["charged"] - e["live_tile_bytes"] - (e["operator_bytes"] - (e.get("disk_bytes") or 0)) for e in r["trace"] if e["event"] in ("on disk", "before restore")]
    refused = sum(e["event"] == "restore refused" for e in r["trace"])
    bit = None if same is None or f is None or same[1] is None else all(np.array_equal(f[c], same[1][c]) for c in ("TE", "TM"))
    e = err(f, ref); gate = (r.get("quality_gate") or {}).get("passed")
    print("%-34s %-10s gate=%-5s wall=%6.1fs  vs Dense=%s  identical to main=%s  pair=%s %s  uncharged-or-phantom bytes at spool events=%s refused restores=%d %s" % (
        os.path.basename(name), r["outcome"], gate, r["wall_seconds"], "%.2e" % e if e is not None else "-", bit, acts, reasons, phantom, refused, (r.get("message") or "")[:90]))
    return r, f
ref = load("results/f3_dense_ref")[1]; print("3 GHz, default hierarchical threshold; reference results/f3_dense_ref (Dense certified)")
for kind in ("off_9", "auto_9", "auto_4.5", "auto_2.25", "auto_1.125", "auto_0.5625", "auto_0.28125", "auto_0.140625", "off_0.5625", "off_0.28125"):
    main = line("results/f3_m5d_" + kind, ref); line("results/f3_m5d_fix_" + kind, ref, main)
