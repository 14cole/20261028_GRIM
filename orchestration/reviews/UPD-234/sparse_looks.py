"""sparse_looks.py CHECKOUT SEED COUNT [range]: sweeps in which some looks or frequencies have no, one or two samples left. Every method of ISAR and Composite, Mask Cut's source and Azimuth vs. Downrange: which end in an error, and is a target at the center still 0 dB?"""
import sys, warnings, collections; warnings.simplefilter('ignore')
import numpy as np
tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.geometry import blank_unsupported
from GRIM_Backend.isar.masking import image_from_band
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
errors, seen, levels = collections.Counter(), collections.Counter(), collections.defaultdict(list); example = {}
def left(r, n): return r.choice(n, int(r.integers(0, 3)), replace=False)
for k in range(count):
    r = np.random.default_rng([seed, k]); az = np.arange(int(r.integers(12, 60)))*r.choice([.25, .5, 1.]); az -= az.mean()*r.choice([0, 1]); f = 9+np.arange(int(r.integers(12, 50)))*.02
    if r.random() < .3: az = np.r_[az, az[-1]+np.arange(1, 12)*2*(az[1]-az[0])]
    z = np.ones((len(az), len(f)), np.complex64); kinds = []
    for kind in r.permutation(['last look', 'first look', 'some looks', 'last frequency', 'first frequency', 'some frequencies', 'random samples'])[:int(r.integers(1, 4))]:
        kinds.append(str(kind)); m = np.zeros(z.shape, bool)
        if 'look' in kind:
            for i in ([-1] if 'last' in kind else [0] if 'first' in kind else r.choice(len(az), int(r.integers(1, 5)), replace=False)): m[i] = True; m[i, left(r, len(f))] = False
        elif 'frequenc' in kind:
            for j in ([-1] if 'last' in kind else [0] if 'first' in kind else r.choice(len(f), int(r.integers(1, 5)), replace=False)): m[:, j] = True; m[left(r, len(az)), j] = False
        else: m = r.random(z.shape) < r.choice([.02, .2, .6])
        z[m] = np.nan
    order = np.argsort(az % 360); g = RcsGrid((az % 360)[order], np.zeros(1), f, ['HH'], z[order][:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=dict(time_convention='exp(+jwt)'))
    for mode in ('coherent', 'composite')*(len(sys.argv) < 5):
        for way in ('auto', 'accurate', 'fast'):
            name = f'{mode} {way}'; seen[name] += 1
            try:
                b = form_isar(g, aperture_mode=mode, reconstruction=way, composite_side=96)[0][0]; m = blank_unsupported(b, np.array(b['magnitude'], float)); x, y = np.asarray(b['x_range']), np.asarray(b['y_range'])
                here = m[abs(x).argmin(), abs(y).argmin()]; levels[name].append(20*np.log10(here) if here > 0 else np.nan)
            except Exception as e: key = (name, type(e).__name__, str(e)[:110]); errors[key] += 1; example.setdefault(key, (k, kinds))
    seen['azimuth against range'] += 1
    try:
        a = np.asarray(g.azimuths); p = prepare_azimuth_range(PlotRequest('az_vs_range', g, (PlotPlan('a', g, (range(len(a)), [0], range(len(f)), [0])),), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]; levels['azimuth against range'].append(np.nanmin(np.nanmax(p['display'], axis=1)[np.isfinite(p['display']).any(axis=1)]))
    except Exception as e: key = ('azimuth against range', type(e).__name__, str(e)[:110]); errors[key] += 1; example.setdefault(key, (k, kinds))
print('==', tree.rsplit('/', 1)[-1], count, 'sweeps')
for name in seen: v = np.array(levels[name], float); print(f'  {name:22s} {len(v):4d} images, center not shown in {np.isnan(v).sum()}, level there {np.nanmin(v) if np.isfinite(v).any() else 0:.2f} to {np.nanmax(v) if np.isfinite(v).any() else 0:.2f} dB')
for key, n in errors.most_common(): print(f'  {n:4d} x {key}, such as {example[key]}')
