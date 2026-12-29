"""Frequencies that several files share, in PPT: random axes in Hz, kHz, MHz and GHz with neighbors closer than 1 kHz, values off by rounding, gaps, other orders.
Own rule, by going through all pairs: a frequency is shared if one stored value of each file lies within 1 kHz and all of them are each other's closest.
ppt_frequencies.py CHECKOUT SEED SECONDS"""
import sys, time, itertools
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]
import warnings; warnings.simplefilter('ignore')
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import NamedGrid, get_plot_availability, build_azimuth_specs
rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); counts = dict(sets=0, offered=0, lost=0, extra=0, wrong_row=0, refused=0); FACTOR = {'Hz': 1e9, 'kHz': 1e6, 'MHz': 1e3, 'GHz': 1.}
def make(ghz, unit, level):
    f = np.asarray(ghz) * FACTOR[unit]; az = np.arange(0., 40., 10.); rcs = np.zeros((4, 1, len(f), 1), complex); rcs[:] = np.sqrt(level + np.arange(len(f)))[None, None, :, None]
    return RcsGrid(az, [0.], f, ['VV'], rcs, units={'frequency': unit, 'azimuth': 'deg', 'elevation': 'deg'}, rcs_domain='power_phase') if False else RcsGrid(az, [0.], f, ['VV'], rcs, units={'frequency': unit, 'azimuth': 'deg', 'elevation': 'deg'})
def shared(axes, tol):     # all values in Hz
    out = []
    for v in axes[0]:
        row, ok = [], True
        for a in axes:
            j = int(np.argmin(np.abs(a - v))); row.append(j); ok &= abs(a[j] - v) <= tol * (1 + 1e-9)
        if not ok: continue
        vals = [a[j] for a, j in zip(axes, row)]
        ok = all(int(np.argmin(np.abs(a - w))) == j for a, j in zip(axes, row) for w in vals) and max(vals) - min(vals) <= tol * (1 + 1e-9)     # every file against every other one
        if ok: out.append((v, tuple(row)))
    return out
while time.time() < end:
    n = int(rng.integers(2, 4)); base = np.sort(rng.choice(np.arange(1, 400), int(rng.integers(2, 25)), replace=False)) * float(rng.choice([.01, .05, .1])); axes = []; grids = []
    for k in range(n):
        f = base[rng.random(base.size) > rng.choice([0, 0, .2])]
        if f.size < 2: f = base
        f = f + rng.choice([0., 1e-7, 3e-7, 6e-7]) * rng.choice([-1, 0, 1], f.size)                       # up to 600 Hz beside
        if rng.random() < .4: extra = rng.choice(f, max(1, f.size // 4), replace=False) + rng.choice([4e-7, 8e-7, 1.5e-6, 5e-6]) * rng.choice([-1, 1]); f = np.r_[f, extra]     # two of one file, 400 Hz to 5 kHz apart
        f = np.unique(f); unit = str(rng.choice(['Hz', 'kHz', 'MHz', 'GHz']))
        if rng.random() < .3: f = np.float64(np.float32(f * FACTOR[unit])) / FACTOR[unit]; f = np.unique(f)
        if rng.random() < .2: f = f[::-1]
        axes.append(f)
        grids.append((f, unit, float(rng.uniform(1, 5))))
    unit = grids[0][1] if rng.random() < .8 else None; named = []
    try:
        for k, (f, u, lev) in enumerate(grids): named.append(NamedGrid(f'set {k}', make(f, unit or u, lev)))
        got = get_plot_availability(named)
    except ValueError as e:
        counts['refused'] += 1; continue
    counts['sets'] += 1; stored = [np.asarray(x.grid.frequencies, float) * 1e9 / FACTOR[got.frequency_unit] if (x.grid.units or {}).get('frequency', got.frequency_unit) == got.frequency_unit else np.asarray(x.grid.frequencies, float) * 1e9 / FACTOR[x.grid.units['frequency']] for x in named]
    want = shared(stored, 1e3); have = np.asarray(got.frequencies) * 1e9 / FACTOR[got.frequency_unit]; counts['offered'] += have.size
    clear = lambda v: all(abs(abs(a - v) - 1e3).min() > 1 and (a.size < 2 or np.diff(np.sort(np.abs(a - v))[:2])[0] > 1) for a in stored)      # no tie
    sure = [w for w in want if all(clear(a[j]) for a, j in zip(stored, w[1]))]; lost = [w for w in sure if not np.any(np.abs(have - w[0]) < .5)]; extra = [h for h in have if not any(abs(h - w[0]) < 1. for w in want) and all(abs(np.abs(a - h) - 1e3).min() > 1 for a in stored)]
    counts['lost'] += len(lost); counts['extra'] += len(extra)
    if (lost or extra) and counts['lost'] + counts['extra'] < 12: print('CHECK', 'lost', [f'{w[0]:.1f}' for w in lost][:3], 'extra', [f'{h:.1f}' for h in extra][:3], 'near', [[f'{x:.1f}' for x in a[np.abs(a - (lost[0][0] if lost else extra[0])) < 6e3]] for a in stored])
    if have.size and hasattr(got, 'rows_of_frequencies'):
        rows = got.rows_of_frequencies(got.frequencies)
        for h, *r in zip(have, *rows): counts['wrong_row'] += any(abs(a[j] - h) > np.abs(a - h).min() + 1e-3 for a, j in zip(stored, r))
        if counts['sets'] % 7 == 0:
            pick = sorted(rng.choice(len(have), min(3, len(have)), replace=False).tolist()); specs = build_azimuth_specs(named, frequencies=[got.frequencies[i] for i in pick], elevation=0., polarization='VV')
            for i, spec in zip(pick, specs):
                for s, a, g, j in zip(spec.series, stored, grids, [r[i] for r in rows]): counts['wrong_row'] += abs(10 ** (float(np.asarray(s.y, float)[0]) / 10) / (g[2] + int(j)) - 1) > 1e-3
print(tree.name, 'seed', sys.argv[2], counts)
