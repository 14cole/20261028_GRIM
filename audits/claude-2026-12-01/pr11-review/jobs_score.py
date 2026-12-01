"""Whole-job scores.  python jobs_score.py"""
import json, os, glob
import numpy as np
from mapping import back, err
R = "results"; P = ("TE", "TM")
def load(tag):
    if not os.path.exists(f"{R}/{tag}.json"): return None, None
    j = json.load(open(f"{R}/{tag}.json")); return j, (np.load(f"{R}/{tag}.npz") if j.get("published") else None)
fmt = lambda d: " ".join(f"{p} {d[p]:.2e}" for p in P)
print("plain control (no thin gaps), mapping noise")
for tree in ("main", "pr11"):
    _, o = load(f"plain_{tree}_O")
    for w in ("A", "B"):
        _, z = load(f"plain_{tree}_{w}"); print(f"  {tree} {w} mapped back vs O: " + fmt({p: err(back(z[p], w), o[p]) for p in P}))
jr, ref = load("ref_gapped")
if jr: print("\nNystrom reference:", {k: jr.get(k) for k in ("published", "panels", "unknowns", "refusal")})
for mesh in ("5_8", "8_12", "auto"):
    print(f"\ngapped, mesh {mesh}")
    f = {}
    for tree in ("main", "pr11"):
        for w in ("O", "A", "B"):
            tag = f"gapped_{tree}_{w}_{mesh}" if mesh != "auto" else f"auto_{tree}_{w}"; j, z = load(tag)
            if j is None: continue
            t = json.load(open(f"{R}/{tag}.tree.json")) if os.path.exists(f"{R}/{tag}.tree.json") else {}
            if z is None: print(f"  {tree} {w}: REFUSED after {t.get('wall_s', 0):.0f} s, {t.get('tree_peak_mib', 0):.0f} MiB: {j.get('refusal', '')[:230]}"); continue
            f[tree, w] = {p: back(z[p], w) for p in P}
            line = f"  {tree} {w}: panels {j['panels']} unknowns {j['unknowns']} degree {j.get('degree')} residual {j['residual']:.1e} wall {t.get('wall_s', 0):.1f} s peak {t.get('tree_peak_mib', 0):.0f} MiB"
            if ref is not None: line += "; vs Nystrom " + fmt({p: err(f[tree, w][p], ref[p]) for p in P})
            print(line)
    for tree in ("main", "pr11"):
        for w in ("A", "B"):
            if (tree, w) in f and (tree, "O") in f: print(f"  {tree}: {w} mapped back vs O: " + fmt({p: err(f[tree, w][p], f[tree, 'O'][p]) for p in P}))
    for w in ("O", "A", "B"):
        if ("main", w) in f and ("pr11", w) in f: print(f"  pr11 vs main at {w}: " + fmt({p: err(f['pr11', w][p], f['main', w][p]) for p in P}))
print("\ncost, gapped O 8 PPW / 12 layers, fresh processes")
for tree in ("main", "pr11"):
    t = [json.load(open(x)) for x in sorted(glob.glob(f"{R}/t_{tree}_?.tree.json"))]
    if t: print(f"  {tree}: wall " + " ".join(f"{x['wall_s']:.1f}" for x in t) + f" (median {np.median([x['wall_s'] for x in t]):.1f}); peak MiB " + " ".join(f"{x['tree_peak_mib']:.0f}" for x in t))
for x in sorted(glob.glob(f"{R}/count_*.json")): print(" ", os.path.basename(x), json.load(open(x)))
