"""The two-conductor 0.3 mm gap needs a deeper reference in TE (the slot is near a half-wave resonance).
GRIM_ROOT=<0ebf027> python twin_ref.py     overwrites results/ref/twin.* with the converged sequence."""
import json
import numpy as np
import fx
from fx import methods
A = np.arange(0.0, 360.0, 2.0); lam = fx.shortest_wavelength("twin"); ghz = 4.0
save, record, sols = dict(angles_deg=A), dict(name="twin", ghz=ghz, levels=[]), []
plans = [("graded", dict(layers=L, fixed=lam / d)) for d, L in ((8, 12), (16, 14), (32, 16), (64, 16))] + [("uniform", dict(density=n)) for n in (80, 160, 320)]
for kind, kw in plans:
    r = methods.ghost(fx.text("twin", **kw), ghz, A, threads=4, factorization="dense", basis_order=3)
    tag = kind + "_" + "_".join(str(round(v, 6)) for v in kw.values()); sols.append((tag, r))
    record["levels"].append(dict(kind=kind, **{k: float(v) for k, v in kw.items()}, **r["info"]))
    for p in ("TE", "TM"): save[f"{tag}_{p}"] = r[p]
    print(tag, r["info"]["unknowns"], "%.1f s" % r["info"]["wall_s"], flush=True)
ref = sols[3][1]            # finest graded
record["pairs"] = {p: {tag: methods.rel(r[p], ref[p]) for tag, r in sols} for p in ("TE", "TM")}
record["uncertainty"] = {p: max(methods.rel(sols[2][1][p], ref[p]), methods.rel(sols[-1][1][p], ref[p])) for p in ("TE", "TM")}
for p in ("TE", "TM"): save["ref_" + p] = ref[p]
np.savez_compressed("results/ref/twin.npz", **save); json.dump(record, open("results/ref/twin.json", "w"), indent=1, default=str)
print(json.dumps(record["pairs"], indent=1), record["uncertainty"])
