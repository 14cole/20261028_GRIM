"""Independent check of Codex's counterexample to the P2/P3 route: my 0.30 mm two-conductor fixture near its
slot resonance.  GRIM_ROOT=<0ebf027> python twin_check.py  -> results/twin_check.json, results/twin_fields.npz
Reference per frequency: shipping GHOST on uniform meshes at 160 and 320 points per wavelength, third order, and
320 at second order; uncertainty = largest disagreement with the finest third-order solution (single code)."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx, routes
from fx import methods

A = np.arange(0.0, 360.0, 2.0); rows, save = [], dict(angles_deg=A)
for ghz in (4.2, 4.3, 4.4, 4.5):
    fx.FIXTURES["twin"] = (ghz,) + fx.FIXTURES["twin"][1:]
    refs = [methods.ghost(fx.text("twin", density=d), ghz, A, threads=4, factorization="dense", basis_order=o) for d, o in ((320, 3), (160, 3), (320, 2))]
    ref = refs[0]; unc = {p: max(methods.rel(r[p], ref[p]) for r in refs[1:]) for p in ("TE", "TM")}
    for p in ("TE", "TM"): save[f"ref_{ghz}_{p}"] = ref[p]
    print(ghz, "reference uncertainty", unc, flush=True)
    for ppw in (16, 20, 24):
        text = fx.text("twin", density=ppw)
        for route, scale in (("S", 1.0), ("A", 1.0), ("B", 1.0), ("B", 0.8)):
            row = dict(ghz=ghz, ppw=ppw, route=route, gate_scale=scale, target=1e-3, reference_uncertainty=unc)
            try:
                f, info, pairs = routes.run(route, text, ghz, A, 1e-3 * scale)
                e = {p: methods.rel(f[p], ref[p]) for p in f}
                row.update(published=True, error=e, change=pairs[-1]["change"], degree=info["published_degree"], panels=info["published_panels"], unknowns=info["published_unknowns"],
                           outcome="wrong" if max(e[p] - unc[p] for p in e) > 1e-3 else "correct" if max(e[p] + unc[p] for p in e) <= 1e-3 else "undecided")
                for p in f: save[f"{route}{scale}_{ghz}_{ppw}_{p}"] = f[p]
            except Exception as exc:
                row.update(published=False, outcome="refused", refusal=type(exc).__name__ + ": " + str(exc)[:140])
            rows.append(row)
            print(ghz, ppw, route, scale, row["outcome"], {k: "%.3e" % v for k, v in (row.get("error") or {}).items()}, {k: "%.3e" % v for k, v in (row.get("change") or {}).items()}, row.get("panels"), flush=True)
        json.dump(rows, open("results/twin_check.json", "w"), indent=1, default=str)
np.savez_compressed("results/twin_fields.npz", **save)
