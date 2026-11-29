"""Interior-resonance scan of the direct-trace Nyström formulation, with and without off-boundary equations.

  GRIM_ROOT=<0ebf027> python study_resonance.py results/resonance

Cavity: PEC rectangle 60 x 40 mm.  The coating wavenumber equals the (m, n) eigen-wavenumber of that rectangle at
f = c*pi*sqrt((m/a)^2+(n/b)^2) / (2 pi sqrt(eps)).   Dirichlet modes (m, n >= 1) are the TM hazard, Neumann modes
(m, n >= 0) the TE hazard; every case is run in both polarizations anyway.

Reference at every frequency: shipping GHOST, P3, 160 points per wavelength; its own 80 -> 160 change is recorded.
Probe sets (mine):  generic  = random points, seed 2026;   nodal = core probes on the resonant mode's nodal line;
validation = different random points (seed 7), never given to the solver.
"""
import json, sys
from pathlib import Path
import numpy as np
import methods, fixtures, nystrom_tools as nt

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
A = np.arange(0.0, 360.0, 2.0)
MODES = {"D11": (1, 1), "D21": (2, 1), "N10": (1, 0), "N01": (0, 1)}
RATIOS = (0.99, 0.999, 0.9999, 1.0, 1.0001, 1.001, 1.01)
a, b = fixtures.CAVITY_A, fixtures.CAVITY_B


def nodal_line_probes(mode, generic):
    """Core probes on a nodal line of the mode (where it has one inside the core)."""
    m, n = MODES[mode]
    core = generic["core"].copy()
    if mode == "D21":   core[:, 0] = 0.0                      # sin(2 pi (x + a/2)/a) = 0 on the centre line
    elif mode == "N10": core[:, 0] = 0.0                      # cos(pi (x + a/2)/a) = 0 on the centre line
    elif mode == "N01": core[:, 1] = 0.0
    else:               return None                            # the (1,1) Dirichlet mode has no interior nodal line
    return dict(generic, core=core)


rows = json.load(open(out / "rows.json")) if (out / "rows.json").exists() else []
fields = {k: v for k, v in np.load(out / "fields.npz").items() if k != "angles_deg"} if (out / "fields.npz").exists() else {}
done = {(r["material"], r["mode"]) for r in rows if r["ratio"] == RATIOS[-1] and r["pol"] == "TM" and r["route"] == "generic"}
rows = [r for r in rows if (r["material"], r["mode"]) in done]
for material in ("cavity", "cavity_lossy"):
    outer, core, eps, mu = fixtures.get(material)
    generic = nt.random_probes(outer, core, 2026)
    validation = nt.random_probes(outer, core, 7, counts=(12, 8, 8))
    for mode, (m, n) in MODES.items():
        if (material, mode) in done:
            continue
        f0 = fixtures.cavity_frequency_ghz(m, n, eps)
        for ratio in RATIOS:
            ghz = f0 * ratio
            g80 = methods.ghost(fixtures.geo_text(material, 80), ghz, A, threads=2, factorization="dense", basis_order=3)
            g160 = methods.ghost(fixtures.geo_text(material, 160), ghz, A, threads=2, factorization="dense", basis_order=3)
            problems = {d: nt.Problem(outer, core, ghz, eps, mu, order=8, depth=d) for d in (4, 5)}
            for pol in ("TE", "TM"):
                ref = g160[pol]
                key = f"{material}_{mode}_{ratio:g}_{pol}"
                fields[key + "_ref"] = ref
                routes = {"standard": None, "generic": generic}
                nodal = nodal_line_probes(mode, generic)
                if nodal is not None: routes["nodal"] = nodal
                for route, probes in routes.items():
                    x4, f4, info, d = problems[4].solve(pol, A, probes)
                    x5, f5, info5, _ = problems[5].solve(pol, A, probes)
                    val = problems[4].validation(pol, x4, d, validation)
                    fields[f"{key}_{route}"] = f4
                    row = dict(material=material, mode=mode, ratio=ratio, ghz=ghz, pol=pol, route=route,
                               hazard=("TM" if mode[0] == "D" else "TE") == pol,
                               field_error=methods.rel(f4, ref), reference_last_refinement=methods.rel(g80[pol], ref),
                               mesh_to_mesh_change=methods.rel(f4, f5), unknowns=len(x4), **info,
                               validation=val, validation_worst=max(val.values()))
                    rows.append(row)
                    print(key, route, "err %.1e m2m %.1e res %.1e sv %.1e held %.1e fit %s val %.1e core %.1e" % (
                        row["field_error"], row["mesh_to_mesh_change"], info["relative_residual"], info["smallest_relative_singular_value"],
                        info["heldout_collocation_residual"], "%.1e" % info["fitted_probe_residual"] if "fitted_probe_residual" in info else "-",
                        row["validation_worst"], info["core_trace_peak"]), flush=True)
        json.dump(rows, open(out / "rows.json", "w"), indent=1)
        np.savez_compressed(out / "fields.npz", angles_deg=A, **fields)
