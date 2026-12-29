"""same_statistics.py OLD NEW SEED COUNT: are the numbers of PPT's Statistics (sectors, distributions) the same as before UPD-220? Random files, sweeps, bands, sectors, statistics."""
import sys, os, subprocess, tempfile, pathlib, pickle
if len(sys.argv) == 5:
    import numpy as np
    folder = pathlib.Path(tempfile.mkdtemp()); jobs = [subprocess.Popen([sys.executable, '-W', 'ignore', __file__, *sys.argv[1:5], t, str(folder/n)]) for n, t in (('old', sys.argv[1]), ('new', sys.argv[2]))]
    if any(j.wait() for j in jobs): raise SystemExit('a part failed')
    old, new = (pickle.loads((folder/n).read_bytes()) for n in ('old', 'new')); bad = [i for i, (a, b) in enumerate(zip(old, new)) if a[1:] != b[1:]]
    for i in bad[:6]: print('  ', old[i][0], '\n     was', str(old[i][1:])[:300], '\n     now', str(new[i][1:])[:300])
    print(f'=== seed {sys.argv[3]}: {len(old)} statistics, {sum(isinstance(a[1], str) for a in old)} refused in both, {len(bad)} differ'); raise SystemExit
tree, out = sys.argv[5:7]; sys.path[:0] = [tree, tree+'/tools/GHOST']; os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import inspect, numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import statistics as st
rng = np.random.default_rng(int(sys.argv[3])); kept = []
for i in range(int(sys.argv[4])):
    step = float(rng.choice([.25, .5, 1, 2, 3])); start = float(rng.choice([-180, 0, -30, 12.5, 200])); wide = float(rng.choice([30, 90, 180, 360])); az = start+step*np.arange(int(wide/step)+int(rng.integers(0, 2)))
    if rng.random() < .4: az = np.unique(np.round(np.r_[az, np.arange(start+wide*.4, start+wide*.6, step/5)], 6))
    unit = str(rng.choice(['deg', 'rad'])); f = [9., 10.]; files = []
    for name in 'ab'[:rng.integers(1, 3)]:
        own = az if rng.random() < .5 else az[rng.random(len(az)) > .1]; power = 10**(rng.uniform(-6, 1, (len(own), 1, 2, 1))); power[rng.random(power.shape) < .02] = np.nan
        files.append((name, RcsGrid(np.radians(own) if unit == 'rad' else own, [0.], f, ['VV'], rcs_power=power, units=dict(azimuth=unit, elevation=unit, frequency='GHz', rcs_log_unit='dBsm'))))
    kind = str(rng.choice(['sector_stats', 'sector_stats', 'cdf', 'exceedance'])); more = dict(sector_width_deg=float(rng.choice([5, 7.5, 10, 30, 90])), statistic=str(rng.choice(['mean', 'median', 'max', 'percentile'])), percentile=float(rng.choice([10, 50, 90]))) if kind == 'sector_stats' else {}
    label = f'{i} {kind} {more} {len(az)} looks from {start} by {step} {unit}'
    try:
        plots = st.build_statistical_specs(files, frequencies=f, elevation=0., polarization='VV', kind=kind, **more); plots = plots if isinstance(plots, (list, tuple)) else [plots]
        kept.append((label, [[(str(getattr(s, 'label', '')), np.asarray(s.x, float).tobytes(), np.asarray(s.y, float).tobytes()) for s in p.series] for p in plots], [str(p.title) for p in plots]))
    except Exception as e: kept.append((label, f'{type(e).__name__}: {e}', ''))
pathlib.Path(out).write_bytes(pickle.dumps(kept)); sys.stdout.flush(); os._exit(0)
