"""PPT statistics (CDF, sectors) against my own numbers: repeated looks, stored 360, uneven steps, radians; warning vs what is counted."""
import sys, numpy as np
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../cross_review/results/third_round/scripts'.split('/')))
from ppt_kit import make
from GRIM_Backend.reports import statistics as st
import inspect
print(inspect.signature(st.build_statistical_specs))
rng = np.random.default_rng(3)
def level(n): return rng.uniform(-40, 10, n)
def own(az, lv, stat, width, p=50):
    out = []; lo, hi = az.min(), az.max(); start = lo
    edges = list(np.arange(lo, hi - 1e-4, width)) + [hi]
    a = az.copy(); rep = (abs(a - (a[0] + 360)) < 1e-6); a[rep] = a[0]
    for i, (s, e) in enumerate(zip(edges[:-1], edges[1:])):
        last = i == len(edges) - 2; m = (a >= s - 1e-6) & ((a <= e + 1e-6) if last else (a < e - 1e-6))
        if stat != 'max': m &= ~rep
        v = 10**(lv[m]/10)
        if len(v): out.append(10*np.log10(v.mean() if stat == 'mean' else v.max() if stat == 'max' else np.sort(v)[int(np.ceil(p/100*len(v))) - 1] if stat == 'percentile' else np.median(v)))
    return np.array(out)
bad = 0
for case in range(60):
    k = case % 6
    az = [np.arange(0, 361, 5.), np.arange(-180, 181, 3.), np.unique(np.r_[np.arange(-180, 180, 2.), np.arange(-20, 20, .5)]), np.arange(-45, 46, 1.5), np.r_[np.arange(0, 11), 360.], np.arange(0, 360, 1.)][k]
    lv = level(len(az)); units = dict(azimuth='rad') if case % 2 else None; g = make(az, f=[9.], units=units, level=lv)
    for stat in ('mean', 'median', 'max', 'percentile'):
        width = [30., 45., 10., 7.][rng.integers(4)]
        try: specs = st.build_statistical_specs([('A', g)], frequencies=[9.], elevation=0., polarization='VV', kind='sector_stats', statistic=stat, percentile=80., sector_width_deg=width)
        except Exception as e: print('case', case, k, stat, type(e).__name__, str(e)[:120]); bad += 1; continue
        y = np.asarray(specs[0].series[0].y, float); y = y[np.isfinite(y)]; y = y[np.r_[True, np.diff(y) != 0]] if len(y) else y
        mine = own(az, lv, stat, width, 80.); mm = mine[np.r_[True, np.diff(mine) != 0]]
        same = len(mm) == len(y) and np.allclose(mm, y, atol=1e-3)
        if not same: bad += 1; print('case', case, 'kind', k, stat, width, 'mine', np.round(mm[:6], 2), 'GRIM', np.round(y[:6], 2), len(mm), len(y)) if bad < 8 else None
print('sector statistics that differ from mine:', bad, 'of 240')
g = make(np.arange(0, 361, 5.), f=[9.], level=level(73)); lv = g.my_level[:, 0, 0, 0]
s = st.build_statistical_specs([('A', g)], frequencies=[9.], elevation=0., polarization='VV', kind='cdf')[0]; x, y = np.asarray(s.series[0].x, float), np.asarray(s.series[0].y, float)
print('CDF', len(x), 'points; own', len(np.unique(lv[:-1])), 'y range', np.nanmin(y), np.nanmax(y))
