"""PPT with files that count the same azimuths differently (0 to 350, -180 to 170, 90 to 440), in degrees or radians, in 64 or 32 bits: ppt_counted.py CHECKOUT SEED SECONDS
Every direction of every file must show its own level at the number that the first file gives it, and the statistics of a file and its copy must agree."""
import sys, time, warnings; warnings.simplefilter('ignore')
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import NamedGrid, build_azimuth_specs, get_plot_availability
from GRIM_Backend.reports.statistics import build_statistical_specs
rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); n = dict(sets=0, points=0, wrong=0, missing=0, twice=0, shared_wrong=0, statistics=0, statistics_wrong=0, refused=0); shown = 0
def make(az, level, unit, bits, turn):
    a = np.asarray(az, float); a = (a - turn) % 360 + turn; o = np.argsort(a); a = a[o] if unit == 'deg' else np.radians(a[o]); a = a if bits == 64 else a.astype(np.float32).astype(float)
    rcs = np.zeros((len(a), 1, 2, 1), complex); rcs[:, 0, :, 0] = np.sqrt(np.asarray(level)[o])[:, None]
    return RcsGrid(a, [0.], [8., 9.], ['VV'], rcs, units=dict(azimuth=unit, elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'))
while time.time() < end:
    step = float(rng.choice([.1, .5, 1., 2., 5., 10.])); total = int(round(360/step)); full = rng.random() < .4; first = int(rng.integers(0, total)); size = total if full else int(rng.integers(5, max(6, int(.8*total))))
    size = min(size, 900); base = (first + np.arange(size))*step; k = int(rng.integers(2, 4)); files = []; unit = str(rng.choice(['deg', 'deg', 'rad']))
    for i in range(k):
        keep = np.ones(size, bool) if i == 0 or rng.random() < .5 else rng.random(size) > .15
        az = base[keep]; level = rng.uniform(.01, 10., az.size); files.append((az, level, make(az, level, unit, int(rng.choice([64, 64, 32])), float(rng.choice([0., -180., -90., 90., 350.])))))
    named = [NamedGrid(f'file {i}', f[2]) for i, f in enumerate(files)]; n['sets'] += 1
    try: got = get_plot_availability(named); spec = build_azimuth_specs(named, frequencies=[8.], elevation=0., polarization='VV')[0]
    except ValueError as e: n['refused'] += 1; print('refused', str(e)[:150]) if n['refused'] < 4 else None; continue
    lo, hi = np.degrees(named[0].grid.azimuths[[0, -1]]) if unit == 'rad' else named[0].grid.azimuths[[0, -1]]; bad = 0
    for (az, level, grid), s in zip(files, spec.series):
        x, y = np.asarray(s.x, float), np.asarray(s.y, float); ok = np.isfinite(y); x, y = x[ok], y[ok]; d = np.round(x/step).astype(int) % total; want = dict(zip((np.round(az/step).astype(int) % total).tolist(), (10*np.log10(level)).tolist()))
        n['points'] += len(x); w = sum(abs(want.get(int(j), 99.) - v) > 2e-3 for j, v in zip(d, y)); bad += w; n['wrong'] += w; n['missing'] += len(set(want) - set(d.tolist())); n['twice'] += len(d) - len(set(d.tolist()))
        inside = {j for j in want if any(lo - 1e-3 <= j*step + 360*t <= hi + 1e-3 for t in range(-2, 3))}; n['wrong'] += (o := sum(int(j) in inside and not lo - 2e-3 <= v <= hi + 2e-3 for j, v in zip(d, x))); bad += o      # the first file's numbers
    common = set.intersection(*[set((np.round(f[0]/step).astype(int) % total).tolist()) for f in files]); c = len(got.azimuths) - len(common); n['shared_wrong'] += c != 0; bad += c != 0
    if bad and shown < 5: shown += 1; print('CHECK', unit, 'step', step, 'files', [(len(f[0]), round(float(f[2].azimuths[0]), 3), round(float(f[2].azimuths[-1]), 3)) for f in files], 'shared', len(got.azimuths), 'of', len(common))
    copy = make(files[0][0], files[0][1], unit, 64, float(rng.choice([0., -180., 90.])))
    for kind in ('cdf', 'exceedance', 'sector'):
        try: a, b = (build_statistical_specs(q, frequencies=[8.], elevation=0., polarization='VV', kind=kind)[0].series for q in ([named[0]], [named[0], NamedGrid('copy', copy)]))
        except ValueError as e:
            if n['statistics'] == 0 and shown < 5: shown += 1; print(kind, str(e)[:120])
            continue
        n['statistics'] += 1; same = all(np.asarray(a[0].y).shape == np.asarray(t.y).shape and np.allclose(np.asarray(a[0].y, float), np.asarray(t.y, float), equal_nan=True, atol=1e-6) for t in b); n['statistics_wrong'] += not same
print(tree.name, 'seed', sys.argv[2], n)
