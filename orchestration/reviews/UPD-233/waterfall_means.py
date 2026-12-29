"""waterfall_means.py CHECKOUT SEED SECONDS: Waterfall means over azimuth, elevation and frequency of random files against my own means, also as recorded script; 0 and 360 (or other repeats) stored, samples missing."""
import os, sys, time, warnings
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); warnings.simplefilter('ignore')
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.image_analysis import heatmap_display_plane
from GRIM_Backend.scripting.plotting import plot_datasets
import matplotlib.pyplot as plt
rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3]); count, wrong, worst = 0, [], 0.
while time.time() < end:
    kind = rng.choice(['closed turn', 'open turn', 'sector', 'from -180 to 180', 'more than a turn', 'closed turn in rad'])
    step = rng.choice([10., 15., 30.]); az = dict(zip(('closed turn', 'open turn', 'sector', 'from -180 to 180', 'more than a turn', 'closed turn in rad'), (np.arange(0, 360+step/2, step), np.arange(0, 360-step/2, step), np.arange(20, 200, step), np.arange(-180, 180+step/2, step), np.arange(0, 480, step), np.arange(0, 360+step/2, step))))[kind]
    el, f = np.arange(int(rng.integers(2, 5)))*5., 9+np.arange(int(rng.integers(2, 6)))*.1
    s = 10**(rng.uniform(-30, 10, (len(az), len(el), len(f), 1))/20)*np.exp(2j*np.pi*rng.random((len(az), len(el), len(f), 1))); s[rng.random(s.shape) < rng.choice([0, 0, .15])] = np.nan; s = s.astype(np.complex64)
    rad = kind.endswith('rad'); grid = RcsGrid(np.round(np.deg2rad(az), 6) if rad else az, np.round(np.deg2rad(el), 6) if rad else el, f, ['VV'], s, units=dict(azimuth='rad' if rad else 'deg', elevation='rad' if rad else 'deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
    over = rng.choice(['azimuth', 'azimuth', 'elevation', 'frequency']); names = [n for n in ('azimuth', 'elevation', 'frequency') if n != over]
    if rng.random() < .5: names = names[::-1]
    a = np.arange(len(az)) if rng.random() < .5 else np.sort(rng.permutation(len(az))[:max(3, int(rng.integers(3, len(az))))]); phase = bool(rng.random() < .3)
    power = abs(s[a, :, :, 0].astype(complex))**2; z = s[a, :, :, 0].astype(complex)
    if over == 'azimuth' and kind != 'more than a turn':                                      # each direction once: the first sample that is there
        first = {}
        for i, k in enumerate(a): first.setdefault(int(round(az[k] % 360*1000)) % 360000, []).append(i)
        z = np.array([np.where(np.isfinite(z[v[0]]), z[v[0]], z[v[-1]]) for v in first.values()])
    if phase: u = np.where(np.isfinite(z), z/np.maximum(abs(z), 1e-30), 0)
    k = dict(azimuth=0, elevation=1, frequency=2)[over]; have = np.isfinite(z).sum(k)
    with np.errstate(all='ignore'):
        mean = np.where(have > 0, np.angle(u.sum(k), deg=True), np.nan) if phase else 10*np.log10(np.where(have > 0, np.where(np.isfinite(z), abs(z)**2, 0).sum(k)/np.maximum(have, 1), np.nan))
    rest = [n for n in ('azimuth', 'elevation', 'frequency') if n != over]
    if names != rest: mean = mean.T
    plane = np.asarray(heatmap_display_plane(grid, (a, np.arange(len(el)), np.arange(len(f)), [0]), names[0], names[1], phase=phase)); plane = plane if plane.shape == mean.shape else plane.T
    count += 1; name = f'{kind}, {len(a)} of {len(az)} azimuths, mean over {over}, {"phase" if phase else "power"}, axes {names}'
    off = abs(np.angle(np.exp(1j*np.deg2rad(plane-mean)), deg=True)) if phase else abs(plane-mean)
    if plane.shape != mean.shape or (np.isfinite(plane) != np.isfinite(mean)).any() or np.nanmax(off, initial=0) > (.5 if phase else 1e-3): wrong.append(f'{name}: differs by {np.nanmax(off):.2f}')
    if not phase and rng.random() < .15:
        fig = plot_datasets([('A', grid)], mode='waterfall', azimuths=np.asarray(grid.azimuths)[a], elevations=grid.elevations, frequencies=f, polarization='VV', heatmap_options=dict(axes=tuple(names), aggregation='mean_power'))
        panel, = fig._grim_waterfall_panels; shown = np.asarray(panel['native_display']); shown = shown if shown.shape == mean.shape else shown.T
        if shown.shape != mean.shape or np.nanmax(abs(shown-mean), initial=0) > 1e-3: wrong.append(f'{name}: the recorded script differs by {np.nanmax(abs(shown-mean)) if shown.shape == mean.shape else shown.shape}')
        told = fig.axes[0].get_title()
        if over == 'azimuth' and f'over {len(z)} azimuth' not in told: wrong.append(f'{name}: title "{told}", {len(z)} directions')
        plt.close(fig)
print(f'{TREE.name}: {count} means, {len(wrong)} wrong')
for line in wrong[:8]: print('   ', line)
