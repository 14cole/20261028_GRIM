"""Finite elements + PML: interior-mesh convergence and, separately, the exterior truncation.

  GRIM_ROOT=<0ebf027> python study_fem.py results/fem [part ...]      parts: cylinder truncation wedge shell gap wedge15
"""
import json, sys
from pathlib import Path
import numpy as np
import methods, fixtures, fem

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
parts = sys.argv[2:] or ["cylinder", "truncation", "wedge", "shell", "gap", "wedge15"]
rows = json.load(open(out / "rows.json")) if (out / "rows.json").exists() else []
store = dict(np.load(out / "fields.npz")) if (out / "fields.npz").exists() else {}


def ref(case):
    z = np.load(f"results/ref/{case}.npz")
    return z["angles_deg"], {p: z["ref_" + p] for p in ("TE", "TM")}, z


def run(part, case, fixture, ghz, sides=1440, analytic=None, **kw):
    angles, reference, z = ref(case)
    outer, core, eps, mu = fixtures.get(fixture, sides)
    r = fem.solve(outer, core, ghz, eps, mu, angles, **kw)
    tag = f"{part}_{case}_" + "_".join(f"{k}{v}" for k, v in sorted(kw.items()))
    row = dict(part=part, case=case, settings=kw, dofs=r["info"]["dofs"], triangles=r["info"]["triangles"], wall_s=r["info"]["wall_s"],
               factor_nnz=r["info"]["TM"]["factor_nnz"], error={p: methods.rel(r[p], reference[p]) for p in ("TE", "TM")})
    if analytic:
        row["error_vs_analytic"] = {p: methods.rel(r[p], z["analytic_" + p]) for p in ("TE", "TM")}
    for p in ("TE", "TM"): store[f"{tag}_{p}"] = r[p]
    rows.append(row)
    print(part, case, kw, "dofs", row["dofs"], "%.1fs" % row["wall_s"], {p: "%.1e" % v for p, v in row["error"].items()}, flush=True)
    json.dump(rows, open(out / "rows.json", "w"), indent=1); np.savez_compressed(out / "fields.npz", **store)


if "cylinder" in parts:
    for ppw in (8, 12, 18, 27, 40):
        run("cylinder", "cylinder360_2.5", "cylinder", 2.5, sides=360, analytic=True, ppw=ppw)
if "truncation" in parts:      # interior mesh fixed (ppw 27); only the exterior treatment changes
    for air, pml, decay in ((0.35, 0.6, 1e-7), (0.2, 0.6, 1e-7), (0.6, 0.6, 1e-7), (0.35, 0.3, 1e-7), (0.35, 1.0, 1e-7),
                            (0.35, 0.6, 1e-3), (0.35, 0.6, 1e-5), (0.35, 0.6, 1e-10), (0.35, 0.15, 1e-7), (0.35, 0.6, 1e-1)):
        run("truncation", "cylinder360_2.5", "cylinder", 2.5, sides=360, ppw=27, air=air, pml=pml, pml_decay=decay)
if "wedge" in parts:
    for ppw in (8, 12, 18, 27):
        run("wedge", "wedge_2.5", "wedge", 2.5, ppw=ppw)
    for ppw in (8, 12, 18, 27):
        run("wedge_graded", "wedge_2.5", "wedge", 2.5, ppw=ppw, corner_ratio=0.3)
    run("wedge_graded", "wedge_2.5", "wedge", 2.5, ppw=40, corner_ratio=0.2)
    for ppw in (12, 18):
        run("wedge_magnetic_graded", "wedge_magnetic_2.5", "wedge_magnetic", 2.5, ppw=ppw, corner_ratio=0.3)
if "shell" in parts:
    for ppw in (12, 18, 27):
        run("shell", "bare_core_2.5", "shell", 2.5, ppw=ppw, corner_ratio=0.3)
        run("bare", "bare_core_2.5", "bare_core", 2.5, ppw=ppw, corner_ratio=0.3)
if "gap" in parts:
    for ppw in (12, 18, 27):
        run("gap", "gap_2.5", "gap", 2.5, ppw=ppw, corner_ratio=0.3)
if "wedge15" in parts:
    for ppw in (8, 12):
        run("wedge15", "wedge_15", "wedge", 15.0, ppw=ppw, corner_ratio=0.3)
