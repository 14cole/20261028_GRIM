"""composite_same_inside.py OLD NEW: a Composite of the same sweep in two checkouts. Where every look that shows a place supports it, the two must be the same; they may differ only where a look had shown a place beyond its own support.
Run without other arguments it starts both checkouts itself."""
import sys, subprocess, tempfile, pathlib
if len(sys.argv) == 3 and not sys.argv[2].endswith('.npz'):
    import numpy as np
    out = pathlib.Path(tempfile.mkdtemp()); files = []
    for i, tree in enumerate(sys.argv[1:]): f = out/f'{i}.npz'; subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, str(f)], check=True); files.append(np.load(f))
    a, b = files; print('looks turned, limits of the outline, steps:')
    for k in a.files:
        x, y = a[k], b[k]; fx, fy = np.isfinite(x), np.isfinite(y); r = np.hypot(*np.meshgrid(*[np.linspace(-1, 1, n) for n in x.shape[::-1]])); both = fx & fy; same = np.isclose(x, y, rtol=1e-9, atol=1e-12, equal_nan=True)
        inner = np.min(r[~same]) if (~same).any() else np.inf
        print(f'  {k}: shown {fx.mean():.1%} -> {fy.mean():.1%} of the plot, gained {(fy & ~fx).sum()}, lost {(fx & ~fy).sum()}, other value {(both & ~same).sum()} of {both.sum()}; all of them higher before: {bool((x[both & ~same] >= y[both & ~same]-1e-12).all())}; first change at {inner:.2f} of the half width from the center')
    sys.exit()
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1]+'/tools/GHOST')
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299792458.; got = {}
for name, half, step in (('5 deg', 5, .25), ('15 deg', 15, .25), ('30 deg', 30, .5), ('60 deg', 60, .5)):
    az = np.arange(-half, half+1e-9, step); f = np.linspace(8., 12., 81); k = 4*np.pi*f*1e9/C; a = np.radians(az); s = sum(g*np.exp(1j*np.outer(np.cos(a)*x+np.sin(a)*y, k)) for g, x, y in ((1., .2, .1), (.5, -.3, .25), (.3, .05, -.4)))
    grid = RcsGrid(az, [0.], f, ['VV'], s[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
    bands, _ = form_isar(grid, azimuth_indices=range(len(az)), frequency_indices=range(len(f)), aperture_mode='composite', window='Hanning'); got[name] = np.asarray(bands[0]['magnitude'], float)
np.savez(sys.argv[2], **got)
