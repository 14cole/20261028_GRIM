"""counts_and_patterns.py CHECKOUT SEED SECONDS: three things that UPD-260 changed in the PPT tab, against counts made by hand here.
1. The title of an azimuth band: common directions and how many of them are valid at each frequency (sweeps with 0 and 360 deg stored, missing samples, bands across north).
2. "Fixed horizontal-axis limits clip N of M": levels of an exceedance or CDF curve below or above a typed range, equal levels included.
3. Line patterns: the user's own colors and patterns stay; two datasets in the same default color never share a pattern while one is free."""
import os
import re
import sys
import time

sys.dont_write_bytecode = True
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np

tree, seed, much = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid                            # noqa: E402
from GRIM_Backend.reports import workspace as ws                          # noqa: E402
from GRIM_Backend.reports.plot_data import build_frequency_spec           # noqa: E402
from GRIM_Backend.reports.statistics import build_statistical_specs       # noqa: E402


def grid(az, el, f, power):
    return RcsGrid(az, el, f, ['VV'], rcs_power=power, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))


Workspace = next(c for c in vars(ws).values() if isinstance(c, type) and hasattr(c, '_axis_clipping_warnings'))
begun, tried, wrong = time.time(), np.zeros(3, int), np.zeros(3, int)
number = 0
while time.time() - begun < much:
    rng = np.random.default_rng([seed, number])
    number += 1
    # 1. azimuth bands
    step = rng.choice([2., 5., 10.])
    whole = rng.random() < .5
    az = np.arange(0., 360. + step / 2, step) if whole else np.arange(-90., 90. + step / 2, step)
    f = np.sort(rng.choice(np.arange(1., 12.), rng.integers(1, 5), replace=False))
    low, high = np.sort(rng.choice(az, 2, replace=False))
    band = (low, high) if not whole or rng.random() < .6 else (high, low)
    grids, counts = [], set()
    inside = (az >= band[0]) & (az <= band[1]) if band[0] <= band[1] else (az >= band[0]) | (az <= band[1])
    direction = np.round(az % 360. if whole else az, 6)
    places = np.unique(direction[inside])
    # A direction stored twice, at 0 and 360, counts as valid if one of its two samples is, even if the band ends at the other one.
    inside = np.isin(direction, places)
    where = direction[inside]
    for _ in range(rng.integers(1, 4)):
        power = 10 ** rng.uniform(-4, 2, (len(az), 1, len(f), 1))
        power[rng.random(power.shape) < rng.choice([0., .1, .4])] = np.nan
        grids.append((f'set {len(grids)}', grid(az, [0.], f, power)))
        here = np.isfinite(power[inside, 0, :, 0])
        for n in range(len(f)):
            counts.add(sum(here[where == p, n].any() for p in places))
    if len(places) >= 1:
        try:
            title = build_frequency_spec(grids, azimuth=None, elevation=0., polarization='VV', azimuth_band=band, azimuth_percentile=float(rng.choice([10, 50, 90]))).title
        except ValueError as exc:
            if 'no valid linear-power' not in str(exc):
                raise
        else:
            tried[0] += 1
            all_of = len(places)
            want = f'({all_of} common samples' + ('' if min(counts) == all_of else f', {min(counts)} valid' if len(counts) == 1 else f', {min(counts)} to {max(counts)} valid') + ';'
            if want not in title:
                wrong[0] += 1
                print('band', seed, number - 1, 'want', want, 'got', title)
    # 2. levels outside a typed range
    n = int(rng.integers(3, 40))
    angles = np.arange(float(n))
    levels = rng.integers(-20, 20, n) * rng.choice([.5, 1., 2.5])
    kind = str(rng.choice(['exceedance', 'cdf']))
    specs = build_statistical_specs([('A', grid(angles, [0.], [3.], 10 ** (levels.reshape(-1, 1, 1, 1) / 10)))], frequencies=[3.], elevation=0., polarization='VV', kind=kind)
    a, b = np.sort(rng.choice(np.arange(-60., 61.), 2, replace=False)) - .25
    said = ' '.join(Workspace._axis_clipping_warnings(specs, x_limits=(a, b), x_step=None, y_limits=None, y_step=None))
    outside = int(((levels < a) | (levels > b)).sum())
    want = '' if not outside else 'contain no stored' if outside == n else f'clip {outside} of {n} plotted'
    tried[1] += 1
    if (want not in said) or (not want and said):
        wrong[1] += 1
        print('levels', seed, number - 1, kind, 'want', want or 'nothing', 'got', said or 'nothing')
    # 3. line patterns
    many = int(rng.integers(1, 40))
    usual = str(rng.choice(['-', '--', ':', '-.']))
    chosen = [str(rng.choice(['-', '--', ':', '-.'])) if rng.random() < .2 else None for _ in range(many)]
    own = [bool(rng.random() < .2) for _ in range(many)]
    got = ws._line_patterns(chosen, own, usual)
    tried[2] += 1
    colors = 6
    bad = len(got) != many or any(c is not None and g != c for c, g in zip(chosen, got))
    for i in range(many):
        if chosen[i] is None:
            if i < colors or own[i]:
                bad |= got[i] != usual
            else:
                before = [j for j in range(i % colors, many, colors) if j != i and not own[j] and (j < i or chosen[j] is not None)]
                used = {got[j] for j in before}
                bad |= got[i] in used and len(used) < 4
    if bad:
        wrong[2] += 1
        print('patterns', seed, number - 1, usual, chosen, own, got)
print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: titles of bands {wrong[0]} of {tried[0]} wrong, levels outside a typed range {wrong[1]} of {tried[1]}, line patterns {wrong[2]} of {tried[2]}', flush=True)
os._exit(0)
