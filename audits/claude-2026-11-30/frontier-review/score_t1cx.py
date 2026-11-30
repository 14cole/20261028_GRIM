"""Score Codex's own unmodified localcorner runs (twin gap, square resonance) against my independent references.
python score_t1cx.py <Codex localcorner results directory>   (copies raw npz/json/time/log into results/t1cx/raw)"""
import json, sys, shutil, re, os
from pathlib import Path
import numpy as np
src = Path(sys.argv[1]); raw = Path("results/t1cx/raw"); raw.mkdir(parents=True, exist_ok=True)
for f in src.iterdir():
    if f.suffix in (".npz", ".json", ".log"): shutil.copy(f, raw / f.name)
err = lambda a, b: float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
fstar = 299792458 * 2 ** .5 / (2 * .04) * 1e-9
def ref_for(rec):
    if rec["case"] == "twin": return "twin5", np.load("results/cxref/twin5_12_16.npz")
    off = rec["ghz"] / fstar - 1; tag = min(("0", "0.0001", "0.01"), key=lambda s: abs(float(s) - off)); return f"square_{tag}", np.load(f"results/cxref/square_{tag}_12_16.npz")
rows = {}
for t in sorted(raw.glob("*.time.json")):
    tag = t.name[:-10]; tm = json.loads(t.read_text()); row = dict(wall_s=tm["process_wall_s"], returncode=tm["returncode"])
    if (raw / (tag + ".npz")).exists() and (raw / (tag + ".json")).exists():
        rec = json.loads((raw / (tag + ".json")).read_text()); z = np.load(raw / (tag + ".npz")); name, ref = ref_for(rec)
        row.update(ref=name, err={p: err(z[p], ref[p]) for p in ("TE", "TM")}, scale={p: abs(np.vdot(ref[p], z[p]) / np.vdot(ref[p], ref[p])) for p in ("TE", "TM")},
                   peak_mib=rec.get("process_peak_mib"), **{k: rec.get(k) for k in ("method", "case", "sub", "depth", "order", "ghz", "cross_order", "face_sub", "global_dofs_per_channel", "panels", "galerkin_degree", "diagnostics")})
    else:
        log = (raw / (tag + ".log")).read_text().strip().splitlines(); row["refusal"] = log[-1][:300] if log else "no output"
    rows[tag] = row
# one-dimension pairs within the corner-compressed family on the twin gap case
keys = ("sub", "depth", "order", "cross_order", "face_sub"); fam = {t: r for t, r in rows.items() if r.get("method") in ("rcip", "full") and r.get("case") == "twin" and "err" in r}
pairs = []
for a, ra in fam.items():
    for b, rb in fam.items():
        if ra["method"] != rb["method"]: continue
        diff = [k for k in keys if ra[k] != rb[k]]
        if len(diff) == 1 and rb[diff[0]] > ra[diff[0]]:
            A, B = np.load(raw / (a + ".npz")), np.load(raw / (b + ".npz")); ch = {p: err(A[p], B[p]) for p in ("TE", "TM")}
            pairs.append(dict(coarse=a, fine=b, dimension=diff[0], change=ch, fine_error=rb["err"], ratio={p: rb["err"][p] / max(ch[p], 1e-300) for p in ch},
                              disguised={f"{t:g}": [p for p in ch if ch[p] <= t and rb["err"][p] > t] for t in (1e-3, 1e-4)}))
json.dump(dict(rows=rows, pairs=pairs), open("results/t1cx_score.json", "w"), indent=1, default=str)
for t, r in rows.items():
    print(t, "%.1fs" % r["wall_s"], {p: f"{v:.1e}" for p, v in r["err"].items()} if "err" in r else r.get("refusal"), {p: f"{v:.4f}" for p, v in r.get("scale", {}).items()})
print()
for p in pairs: print(p["dimension"], p["coarse"], "->", p["fine"], {a: f"{b:.1e}" for a, b in p["change"].items()}, {a: f"{b:.1e}" for a, b in p["fine_error"].items()}, {a: f"{b:.1f}" for a, b in p["ratio"].items()}, p["disguised"])
