"""Random datasets through PPT's statistics and azimuth-band percentiles. Usage: ppt_cases.py OUT SEED CASES"""
import json, math, sys, warnings
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import build_frequency_spec, build_azimuth_specs
from GRIM_Backend.reports.statistics import build_statistical_specs
try:
    from GRIM_Backend.reports.plot_data import repeated_look_warnings
except ImportError:
    repeated_look_warnings = None
warnings.simplefilter('ignore')
out, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = np.random.default_rng(seed)
pick = lambda *options: options[rng.integers(len(options))]


def numbers(values):
    return [None if not np.isfinite(v) else float(v) for v in np.ravel(np.asarray(values, float))]


results = []
for case in range(count):
    step = pick(1., 2., 2.5, 5., 7.5, 10., 30.)
    start = pick(-180., 0., -90., 10., -10.)
    kind_of_sweep = pick('part', 'open turn', 'closed turn', 'closed turn', 'closed turn', 'long')
    span = {'part': pick(60., 120., 330.), 'open turn': 360 - step, 'closed turn': 360.,
            'long': pick(360 + step, 540., 720.)}[kind_of_sweep]
    base = start + step * np.arange(round(span / step) + 1)
    unit, dtype = pick('deg', 'deg', 'rad'), pick(np.float64, np.float32)
    frequencies = np.array([9., 10.]) if rng.random() < .5 else np.array([10.])
    sets = []
    for number in range(pick(1, 1, 2)):
        az = base.copy()
        if number and rng.random() < .4:                 # an overlay with fewer looks, the two ends kept or not
            keep = rng.random(az.size) < .8
            keep[0], keep[-1] = rng.random(2) < .7
            if keep.sum() > 3: az = az[keep]
        order = pick('up', 'down', 'rolled', 'pieces')
        az = {'up': az, 'down': az[::-1], 'rolled': np.roll(az, int(rng.integers(az.size))),
              'pieces': np.concatenate([az[i::3] for i in rng.permutation(3)])}[order]
        power = .01 * rng.lognormal(0, 1, (az.size, frequencies.size))
        for share, value in ((pick(0, 0, .1), np.nan), (pick(0, 0, .1), 0.)):
            power[rng.random(power.shape) < share] = value
        low, high = np.flatnonzero(az == base[0]), np.flatnonzero(az == base[-1])
        if low.size and high.size:
            what = pick('equal', 'other', 'other', 'first missing', 'last missing', 'both missing', 'one far stronger')
            if what == 'equal': power[high] = power[low]
            if what == 'first missing': power[low] = np.nan
            if what == 'last missing': power[high] = np.nan
            if what == 'both missing': power[low] = power[high] = np.nan
            if what == 'one far stronger': power[pick(low, high)] *= 1000
        sets.append((az, power))
    grids = []
    for az, power in sets:
        stored = (az if unit == 'deg' else np.radians(az)).astype(dtype)
        grids.append(RcsGrid(stored, [0.], frequencies, ['VV'], rcs_power=power[:, None, :, None],
                             units={'azimuth': unit, 'elevation': unit, 'frequency': 'GHz'}))
    named = [(f'D{i}', g) for i, g in enumerate(grids)]
    record = dict(case=case, sweep=kind_of_sweep, unit=unit, dtype=np.dtype(dtype).name, step=step, f=frequencies.tolist(),
                  sets=[(az.tolist(), [[None if v != v else float(v) for v in row] for row in np.asarray(g.power, float)[:, 0, :, 0]])
                        for (az, _), g in zip(sets, grids)], answers={})

    def note(name, call):
        try:
            record['answers'][name] = call()
        except ValueError as problem:
            record['answers'][name] = 'refused: ' + str(problem)

    def panels(**options):
        plots = build_statistical_specs(named, frequencies=frequencies, elevation=0., polarization='VV', **options)
        return [dict(note=plot.note, series=[dict(x=numbers(s.x), y=numbers(s.y), n=s.sample_count) for s in plot.series]) for plot in plots]

    width = pick(360., 90., 45., 30., 10., 7., 5., 100.)
    record['width'] = width
    for name in ('cdf', 'exceedance'):
        note(name, lambda: panels(kind=name))
    for statistic in ('mean', 'median', 'max', 'percentile'):
        note(statistic, lambda: panels(kind='sector_stats', sector_width_deg=width, statistic=statistic, percentile=90.))
    lo, hi = sorted(rng.choice(base, 2, replace=False))
    if rng.random() < .4 and kind_of_sweep != 'long': lo, hi = hi, lo
    if rng.random() < .25: lo, hi = base[0], base[-1]
    if rng.random() < .15: hi = base[-1]
    if rng.random() < .15: lo = base[0]
    q, smooth = pick(0., 10., 50., 90., 100.), bool(rng.random() < .5)
    record['band'] = [float(lo), float(hi), q, smooth]
    turn = 1. if unit == 'deg' else math.pi / 180

    def band():
        plot = build_frequency_spec(named, azimuth=None, elevation=0., polarization='VV', azimuth_band=(lo * turn, hi * turn),
                                    azimuth_percentile=q, azimuth_interpolate=smooth)
        return dict(title=plot.title, series=[dict(x=numbers(s.x), y=numbers(s.y)) for s in plot.series])
    note('band', band)
    note('cut', lambda: [[numbers(s.x), numbers(s.y)] for s in build_azimuth_specs(named, frequencies=frequencies, elevation=0., polarization='VV')[0].series])
    if repeated_look_warnings:
        note('warning', lambda: list(repeated_look_warnings(named, elevation=0., polarization='VV', frequencies=frequencies)))
        note('band warning', lambda: list(repeated_look_warnings(named, elevation=0., polarization='VV', azimuth_band=(lo * turn, hi * turn))))
    results.append(record)
json.dump(results, open(out, 'w'))
print(out, len(results), 'cases')
