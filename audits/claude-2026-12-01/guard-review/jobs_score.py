"""Whole-job fields and fresh-process cost.  python jobs_score.py"""
import json, os, glob
import numpy as np
B = "../../claude-2026-11-30/survey-rebuttal/results/b"; R = "results"
err = lambda a, b: max(abs(a - b)) / max(abs(b))
top = np.load(f"{B}/top_held_3.npz"); g8 = np.load(f"{B}/ref_held_3_g8.npz")
print("held, 3 GHz, cubic panels: fields against my Nystrom reference and against the earlier 8 PPW / 12 layer stock solve")
for tag in ("5_8", "8_12"):
    for v in ("stock", "patched", "allpair"):
        f = f"{R}/held_{tag}_{v}"
        if not os.path.exists(f + ".json"): print(f"  {tag} {v}: not run"); continue
        j = json.load(open(f + ".json"))
        if not j.get("published"): print(f"  {tag} {v}: refused: {j.get('refusal', '')[:110]}"); continue
        z = np.load(f + ".npz")
        print(f"  {tag} {v}: panels {j['panels']} unknowns {j['unknowns']} residual {j['residual']:.1e}; vs Nystrom TE {err(z['TE'], top['TE']):.2e} TM {err(z['TM'], top['TM']):.2e}; vs 8/12 stock TE {err(z['TE'], g8['TE']):.2e} TM {err(z['TM'], g8['TM']):.2e}")
    a = [np.load(f"{R}/held_{tag}_{v}.npz") for v in ("stock", "patched", "allpair") if os.path.exists(f"{R}/held_{tag}_{v}.npz")]; a = [x for x in a if "TE" in x.files]
    if len(a) > 1: print(f"  {tag}: largest difference between the variants that ran: " + " ".join(f"{max(err(x[p], a[0][p]) for x in a[1:]):.1e} ({p})" for p in ("TE", "TM")))
print("\nfresh-process cost (seconds wall / MiB process-tree peak), three alternating repeats")
for job in ("mixed24", "shells", "heldauto"):
    ref = None
    for v in ("stock", "patched", "allpair"):
        t = [json.load(open(f)) for f in sorted(glob.glob(f"{R}/t_{job}_{v}_?.tree.json"))]
        if not t: continue
        w = [x["wall_s"] for x in t]; m = [x["tree_peak_mib"] for x in t]; line = f"  {job} {v}: wall " + " ".join(f"{x:.1f}" for x in w) + f" (median {np.median(w):.1f}); peak {max(m):.0f}"
        z = [np.load(f) for f in sorted(glob.glob(f"{R}/t_{job}_{v}_?.npz"))]
        if z:
            keys = [k for k in z[0].files if z[0][k].dtype.kind == "c"]
            if ref is None: ref = z[0]
            line += "; fields vs stock run 1: " + " ".join(f"{max(err(x[k], ref[k]) for x in z):.1e} ({k})" for k in keys)
        print(line)
