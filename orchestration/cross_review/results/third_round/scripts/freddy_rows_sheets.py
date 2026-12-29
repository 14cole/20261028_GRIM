"""Added rows for stacks with a resistive sheet: how far off is the reflection between the exported rows?

usage: freddy_rows_sheets.py CHECKOUT OUT SEED SECONDS
Random stacks on metal: one to three layers of foam or plastic, 2 to 60 mm, with a sheet of 0.3 to 1000 ohm/sq on top or between.
Between the rows, the impedance is read as GHOST does it, and compared with the stack solved at 40 points between two rows.
"""
import sys, time
import numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial, compute_stack_impedance_many
import ibc.impedance_rows as rows

rng = np.random.default_rng(int(sys.argv[3])); end = time.time() + float(sys.argv[4]); ETA0 = rows.ETA0
count = missed = told_less = 0; worst = (0., None); added, slowest = [], 0.
solve = lambda f, layers: compute_stack_impedance_many(f, layers, 'pec')
reflection = lambda z: (z - ETA0) / (z + ETA0)
while time.time() < end:
    layers = []; bulk = int(rng.integers(1, 4)); place = int(rng.integers(0, bulk + 1)); sheet = 10 ** rng.uniform(-.5, 3)
    for i in range(bulk + 1):
        if i == place: layers.append(LoadedLayer(0., False, 0., None, None, is_sheet=True, sheet_resistance=sheet))
        if i < bulk:
            eps = rng.choice([1.05, 1.1, rng.uniform(2, 5)]) * (1 - 1j * 10 ** rng.uniform(-4, -1)); m = ConstantMaterial(eps, 1. + 0j)
            layers.append(LoadedLayer(10 ** rng.uniform(np.log10(2), np.log10(60)) * 1e-3, False, 0., m, m))
    f = np.linspace(2., 18., int(rng.choice([5, 9, 17, 33, 161])))
    begun = time.time(); refined = rows.refine_stack_rows(f, layers); slowest = max(slowest, time.time() - begun)
    g = np.asarray(refined.frequencies if hasattr(refined, 'frequencies') else refined[0], float)
    fine = np.unique(np.concatenate([np.linspace(a, b, 42)[1:-1] for a, b in zip(g[:-1], g[1:])])) if len(g) < 700 else np.linspace(2., 18., 24001)
    exact = np.asarray(solve(fine.tolist(), layers)).ravel(); at = np.asarray(refined.impedance)
    read = np.interp(fine, g, at.real) + 1j * np.interp(fine, g, at.imag)
    off = float(np.max(np.abs(reflection(read) - reflection(exact)))); count += 1; added.append(len(g) - len(f))
    said = float(refined.after)
    if off > .0105:
        missed += 1
        if missed <= 3: print(f'  off by {off:.4f}, FREDDY says {said:.4f}: step {f[1]-f[0]:g} GHz, ' + ', '.join(f'sheet {l.sheet_resistance:.3g} ohm' if l.is_sheet else f'{l.thickness_m*1e3:.1f} mm' for l in layers))
    if off > worst[0]: worst = (off, sheet)
print(f'{count} stacks: more than 0.0105 off {missed}; largest {worst[0]:.4f}; added rows: median {np.median(added):.0f}, most {max(added)}; slowest {slowest:.2f} s')
