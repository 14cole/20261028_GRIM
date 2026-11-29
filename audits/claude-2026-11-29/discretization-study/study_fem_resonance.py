"""Finite elements at the exact core resonance of the lossless cavity fixture (no boundary integral, so no
artificial interior mode).   GRIM_ROOT=<0ebf027> python study_fem_resonance.py   (after study_resonance.py)"""
import numpy as np, fem, fixtures, methods, json
z = np.load("results/resonance/fields.npz"); A = z["angles_deg"]
outer, core, eps, mu = fixtures.get("cavity")
out = []
for mode, (m, n) in (("D11", (1, 1)), ("D21", (2, 1))):
    ghz = fixtures.cavity_frequency_ghz(m, n, eps)
    r = fem.solve(outer, core, ghz, eps, mu, A, ppw=18, corner_ratio=0.3)
    row = dict(mode=mode, ghz=ghz, dofs=r["info"]["dofs"], wall_s=r["info"]["wall_s"],
               error={p: methods.rel(r[p], z[f"cavity_{mode}_1_{p}_ref"]) for p in ("TE", "TM")})
    out.append(row); print(row)
json.dump(out, open("results/fem/resonance_check.json", "w"), indent=1)
