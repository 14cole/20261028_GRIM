"""Do energy balance (optical theorem) and reciprocity on the shipping solver's own bistatic output flag an
inaccurate field without a second mesh?   GRIM_ROOT=<0ebf027> python certificates.py -> results/certificates.json
Lossless bodies only.  With f = i F / 4 (F the stored amplitude): integral |f|^2 d(theta) = -2 pi Re f(forward)."""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
from fx import methods

INC = np.arange(0.0, 360.0, 10.0); OBS = np.arange(0.0, 360.0, 1.0)


def bistatic(text, ghz, threads=4):
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    import ghost_backend.twod.solver as solver
    snap = build_geometry_snapshot(*parse_geometry(text)); t = time.perf_counter()
    with cpu_allocation_scope(threads):
        r = solver.solve_bistatic_rcs_2d(snap, [float(ghz)], [float(a) for a in INC], [float(a) for a in OBS], geometry_units="meters")
    out = {}
    for label, pol in (("VV", "TE"), ("HH", "TM")):
        rows = r["co_solved_samples"][label] if "co_solved_samples" in r else [s for s in r["samples"] if s.get("polarization") == label]
        out[pol] = np.array([complex(s["rcs_amp_real"], s["rcs_amp_imag"]) for s in rows]).reshape(len(INC), len(OBS))
    return out, time.perf_counter() - t, r["metadata"].get("panel_count")


def refs(name, ghz):
    if name == "twin":
        z = np.load("../controller-review/results/twin_fields.npz"); return {p: z[f"ref_{ghz}_{p}"] for p in ("TE", "TM")}
    z = np.load(f"../precision-review/results/ref/{name}.npz"); return {p: z["ref_" + p] for p in ("TE", "TM")}


rows = []
for name, ghz in (("twin", 4.4), ("notch", 3.0), ("diel_pent", 5.0)):
    fx.FIXTURES[name] = (ghz,) + fx.FIXTURES[name][1:]; ref = refs(name, ghz)
    for ppw in (10, 14, 20, 28, 40, 64):
        F, sec, panels = bistatic(fx.text(name, density=ppw), ghz)
        for pol in ("TE", "TM"):
            f = 0.25j * F[pol]; total = np.sum(abs(f) ** 2, axis=1) * np.deg2rad(1.0)
            fwd = np.array([f[i, int((a + 180) % 360)] for i, a in enumerate(INC)])
            energy = abs(total + 2 * np.pi * fwd.real) / total
            sub = f[:, ::10]; recip = np.max(abs(sub - sub.T)) / np.max(abs(sub))          # f(inc a, obs b) against f(inc b, obs a)
            back = np.array([F[pol][i, int(a)] for i, a in enumerate(INC)]); r = ref[pol][::5]
            err = abs(back - r) / np.max(abs(ref[pol]))
            rows.append(dict(fixture=name, ghz=ghz, ppw=ppw, pol=pol, panels=panels, seconds=sec, true_error=float(err.max()), energy_defect_max=float(energy.max()),
                             energy_defect_median=float(np.median(energy)), reciprocity_defect=float(recip),
                             rank_correlation=float(np.corrcoef(np.argsort(np.argsort(err)), np.argsort(np.argsort(energy)))[0, 1])))
            print(name, ppw, pol, panels, "true %.2e  energy max %.2e med %.2e  recip %.2e  rank corr %.2f  %.1f s" % (err.max(), energy.max(), np.median(energy), recip, rows[-1]["rank_correlation"], sec), flush=True)
    json.dump(rows, open("results/certificates.json", "w"), indent=1)
