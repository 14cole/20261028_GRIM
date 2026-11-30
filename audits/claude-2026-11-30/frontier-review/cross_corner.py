"""Cross-analysis of Codex's archived corner-compression fields.  python -I cross_corner.py <archive localcorner/results> <my rerun raw dir> <my reference dir> <out.json>"""
import sys, json
from pathlib import Path
import numpy as np
arch, mine, refd, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
err = lambda a, b: float(np.max(np.abs(a - b)) / np.max(np.abs(b))); fstar = 299792458 * 2 ** .5 / (2 * .04) * 1e-9; rows = {}
for f in sorted(arch.glob("*.npz")):
    tag = f.stem
    if not (tag.startswith("twin") or tag.startswith("square")): continue
    z = np.load(f); rec = json.loads((arch / (tag + ".json")).read_text()); row = {}
    if tag.startswith("twin"): ref = np.load(refd / "twin5_12_16.npz")
    else:
        off = rec["ghz"] / fstar - 1; ref = np.load(refd / ("square_%s_12_16.npz" % min(("0", "0.0001", "0.01"), key=lambda s: abs(float(s) - off))))
    row["archived_vs_my_reference"] = {p: err(z[p], ref[p]) for p in ("TE", "TM")}
    if (mine / (tag + ".npz")).exists():
        m = np.load(mine / (tag + ".npz")); row["archived_vs_my_rerun"] = {p: err(z[p], m[p]) for p in ("TE", "TM")}
    rows[tag] = row
json.dump(rows, open(out, "w"), indent=1)
worst = max((max(r["archived_vs_my_rerun"].values()), t) for t, r in rows.items() if "archived_vs_my_rerun" in r)
print(len(rows), "archived fields;", sum("archived_vs_my_rerun" in r for r in rows.values()), "also rerun; worst archive-vs-rerun difference", worst)
for t, r in rows.items():
    if "archived_vs_my_rerun" not in r: print("not rerun:", t, r["archived_vs_my_reference"])
