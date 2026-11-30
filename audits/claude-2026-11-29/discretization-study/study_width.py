"""How close to an artificial resonance the ordinary solve goes wrong.  Cavity fixtures, order 8 depth 4.
Reference at each frequency: the repaired solve (generic probes), which the scans showed to be at baseline.
GRIM_ROOT=<0ebf027> python study_width.py"""
import json
import numpy as np
import fixtures, methods, nystrom_tools as nt
nt.Problem.DIAGNOSTICS = False
A = np.arange(0.0, 360.0, 2.0); rows = []
for material in ("cavity", "cavity_lossy"):
    outer, core, eps, mu = fixtures.get(material)
    probes = nt.random_probes(outer, core, 2026)
    for mode, f0 in (("outer O11 (air)", fixtures.C0 / 2 * np.hypot(1 / 0.084, 1 / 0.060) / 1e9), ("core D11 (coating)", fixtures.cavity_frequency_ghz(1, 1, eps))):
        for off in (0.0, 1e-9, 1e-8, 1e-7, 1e-6, 1e-5, 1e-4):
            p = nt.Problem(outer, core, f0 * (1 + off), eps, mu, order=8, depth=4)
            row = dict(material=material, mode=mode, relative_offset=off)
            for pol in ("TE", "TM"):
                f = p.solve(pol, A)[1]; g = p.solve(pol, A, probes)[1]
                row[pol] = methods.rel(f, g)
            rows.append(row); print(row, flush=True)
json.dump(rows, open("results/width.json", "w"), indent=1)
