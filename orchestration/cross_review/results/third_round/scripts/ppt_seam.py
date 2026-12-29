"""PPT statistics of files that store the direction at the seam once or twice (0 to 360, -180 to 180): ppt_seam.py CHECKOUT SEED SECONDS
All files have the same directions, so each must give beside the others what it gives alone, in the same warnings too.
The two samples at the seam are equal, different, or one of them is missing. A calculation of my own checks the file alone."""
import sys, time, warnings; warnings.simplefilter('ignore')
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import NamedGrid, repeated_look_warnings
from GRIM_Backend.reports.statistics import build_statistical_specs
rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); n = {}; shown = {}
def count(what, bad, text=''):
    n.setdefault(what, [0, 0]); n[what][0] += 1; n[what][1] += bool(bad)
    if bad and shown.get(what, 0) < 2: shown[what] = shown.get(what, 0) + 1; print('CHECK', what, text)
CUT = dict(frequencies=[8.], elevation=0., polarization='VV')
def make(step, start, closed, seam):
    az = start + np.arange(int(round(360/step)) + closed)*step; level = rng.uniform(-40., 0., len(az))
    if closed: level[-1] = level[0] if seam == 'equal' else 10. if seam != 'last missing' else np.nan; level[0] = np.nan if seam == 'first missing' else level[0]
    rcs = np.sqrt(10**(level/10)).astype(complex)[:, None, None, None]
    return RcsGrid(az, [0.], [8.], ['VV'], rcs, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')), level, closed
def right(level, closed):
    """First sample counts, the repeat fills it, the maximum uses both (guide, "Azimuths one turn apart")."""
    once = level[:-1].copy() if closed else level.copy()
    if closed and not np.isfinite(once[0]): once[0] = level[-1]
    p = 10**(once[np.isfinite(once)]/10); s = np.sort(p); return dict(mean=10*np.log10(p.mean()), median=10*np.log10(np.median(p)), max=np.nanmax(level), percentile=10*np.log10(s[int(np.ceil(.9*len(s))) - 1]))
def one(named, k, kind, **more):
    s = build_statistical_specs(named, kind=kind, **CUT, **more)[0].series[k]; return np.asarray(s.x, float), np.asarray(s.y, float)
def share(x, y, at): return float(np.nanmax(np.where(x >= at, y, 0.)))
while time.time() < end:
    step = float(rng.choice([1., 2., 5., 10.])); files = []
    for i in range(int(rng.integers(2, 4))): files.append(make(step, float(rng.choice([0., -180.])), bool(rng.random() < .7), str(rng.choice(['equal', 'different', 'first missing', 'last missing']))))
    named = [NamedGrid(f'file {i}', f[0]) for i, f in enumerate(files)]; told = ' | '.join(f'{f[0].azimuths[0]:g}..{f[0].azimuths[-1]:g} seam {f[1][0]:.0f}/{f[1][-1]:.0f}' for f in files)
    together = repeated_look_warnings(named, elevation=0., polarization='VV')
    for k, (grid, level, closed) in enumerate(files):
        alone = [named[k]]; ref = right(level, closed)
        for mode in ('mean', 'median', 'max', 'percentile'):
            own, beside = (float(np.nanmax(one(q, j, 'sector_stats', sector_width_deg=360., statistic=mode)[1])) for q, j in ((alone, 0), (named, k)))
            count(f'{mode}, alone', abs(own - ref[mode]) > (1e-3 if mode != 'median' else 99.), f'{own:.2f} for {ref[mode]:.2f}'); count(f'{mode}, beside others', abs(own - beside) > 1e-3, f'{beside:.2f} for {own:.2f} dBsm, file {k} of {told}')
        a, b = (one(q, j, 'exceedance') for q, j in ((alone, 0), (named, k))); at = 5. if np.nanmax(level) > 5 else -20.; count('share at a level, beside others', abs(share(*a, at) - share(*b, at)) > 1e-3, f'{share(*b, at):.2f} for {share(*a, at):.2f} percent, file {k} of {told}')
        mine = repeated_look_warnings(alone, elevation=0., polarization='VV'); count('warning about the two samples', any(m not in together for m in mine), f'file {k} of {told}')
    s = one(named, 0, 'sector_stats', sector_width_deg=30., statistic='mean')[0]; t = one(named[:1], 0, 'sector_stats', sector_width_deg=30., statistic='mean')[0]; count('sector edges of the first file', len(s) != len(t) or np.abs(s - t).max() > 1e-6, f'{s[0]:g}, {s[3]:g} ... {s[-1]:g} for {t[0]:g}, {t[3]:g} ... {t[-1]:g}, {told}')
print(tree.name, 'seed', sys.argv[2]); [print(f'  {k:36s} {v[1]:6d} wrong of {v[0]}') for k, v in n.items()]
