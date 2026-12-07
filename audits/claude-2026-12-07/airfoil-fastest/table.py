"""Table of timing and accuracy.  python table.py results <freq>   Reference field: specified mesh, P3 (finest solve at that frequency),
falling back to the Automatic result. Difference = max |field - ref| / max |ref| over 180 angles, per polarization; dB column is the
largest RCS change at angles within 30 dB of the reference peak."""
import json, sys, glob, os
import numpy as np
d, f = sys.argv[1], sys.argv[2]
ref_name = f"{d}/f{f}_single_basis_order_3.npz"
if not os.path.exists(ref_name): ref_name = f"{d}/f{f}_auto_.npz"
ref = np.load(ref_name); print("reference:", os.path.basename(ref_name))
rows = []
for j in glob.glob(f"{d}/f{f}_*.json"):
    r = json.load(open(j)); z = j[:-5] + ".npz"; acc = ""
    if os.path.exists(z):
        a = np.load(z); parts = []
        for p in ("TE", "TM"):
            rel = np.abs(a[p] - ref[p]).max() / np.abs(ref[p]).max()
            m = np.abs(ref[p]) > np.abs(ref[p]).max() * 10 ** (-30 / 20)
            db = np.abs(20 * np.log10(np.abs(a[p][m]) / np.abs(ref[p][m]))).max()
            parts.append(f"{rel:.1e} / {db:.2f} dB")
        acc = " | ".join(parts)
    name = os.path.basename(j)[len(f"f{f}_"):-5]
    rows.append((r.get("seconds") if "panels" in r and r.get("panels") else 1e9, name, r, acc))
print("case | seconds | panels | order | backend | TE diff / dB | TM diff / dB | note")
for s, name, r, acc in sorted(rows, key=lambda x: x[0]):
    print(f"{name:52s} | {r.get('seconds')} | {r.get('panels')} | {r.get('degree')} | {r.get('backend')} | {acc} | {r.get('error', '')} {str(r.get('message', ''))[:90]}")
