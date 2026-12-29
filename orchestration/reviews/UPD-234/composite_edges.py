"""composite_edges.py CHECKOUT: how much of the area that the looks of a Composite support does it show? Even sweeps, one to six looks of 10 degrees, small to large; the exact area comes from the strips of every azimuth.
Also the same with the looks blanked on the Composite's own grid instead of on the look's coarser pixels (a trial, in memory)."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.geometry import blank_unsupported
from GRIM_Backend.plotting.modes import isar_mode
C = 299_792_458.
def sweep(half, looks, f): return np.linspace(-half, half, looks), f
def supported(az, f, x, y, sub):
    good = np.zeros((len(x), len(y)), bool); step = np.radians(az[1]-az[0]); a, l = C/(4*f[-1]*1e9*step), C/(4*(f[1]-f[0])*1e9)
    for s in sub:
        ok = np.ones_like(good)
        for t in np.radians(az[s['source_indices']]): ok &= (abs(x[:, None]*np.cos(t)-y*np.sin(t)) <= a) & (abs(x[:, None]*np.sin(t)+y*np.cos(t)) <= l)
        good |= ok
    return good
trial = None
if hasattr(isar_mode, 'blank_unsupported') and hasattr(isar_mode, 'affine_transform'):
    from GRIM_Backend.isar.support import is_supported
    def trial(comp, x_axis, y_axis, look, theta):
        outline = kept.pop(); m = look['magnitude']; look = dict(look, magnitude=whole.pop())
        one = np.full(comp.shape, np.nan, np.float32); plain(one, x_axis, y_axis, look, theta); c, s = np.cos(theta), np.sin(theta)
        one[~is_supported(x_axis, y_axis, outline @ [[c, -s], [s, c]])] = np.nan; np.fmax(comp, one, out=comp)
    kept, whole = [], []
    def hold(band, display): kept.append(np.array(band['supported_area'])); whole.append(np.array(display)); return real(band, display)
    plain, real = isar_mode._max_rotated_look, isar_mode.blank_unsupported
for name, (az, f) in {'5 deg, 21 x 21': sweep(5, 21, np.linspace(9, 11, 21)), '5 deg, 41 x 41': sweep(5, 41, np.linspace(9, 11, 41)), '5 deg, 81 x 61': sweep(5, 81, np.linspace(8, 12, 61)), '5 deg, 201 x 201': sweep(5, 201, np.linspace(8, 12, 201)),
        '15 deg, 61 x 41': sweep(15, 61, np.linspace(9, 11, 41)), '30 deg, 121 x 61': sweep(30, 121, np.linspace(8, 12, 61)), '30 deg, 241 x 201': sweep(30, 241, np.linspace(8, 12, 201)), '2 to 4 GHz, 30 deg, 61 x 41': sweep(30, 61, np.linspace(2, 4, 41))}.items():
    said = []
    for way in ('auto', 'accurate', 'fast'):
        for how in ('now', 'trial') if trial else ('now',):
            if how == 'trial': isar_mode._max_rotated_look, isar_mode.blank_unsupported = trial, hold
            g = RcsGrid(az, np.zeros(1), f, ['HH'], np.ones((len(az), 1, len(f), 1), np.complex64), units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=dict(time_convention='exp(+jwt)'))
            b = isar_mode.form_isar(g, aperture_mode='composite', reconstruction=way, composite_side=256)[0][0]
            if how == 'trial': isar_mode._max_rotated_look, isar_mode.blank_unsupported = plain, real
            x, y = np.asarray(b['x_range']), np.asarray(b['y_range']); sx, sy = (max(1, len(v)//300) for v in (x, y)); good = supported(az, f, x[::sx], y[::sy], b['composite_sublooks']); seen = np.isfinite(np.asarray(b['magnitude']))[::sx, ::sy]
            said.append(f'{way} {how}: {(seen & good).sum()/good.sum():.3f} (beyond {(seen & ~good).sum()/good.sum():.3f})')
    print(f"{name:28s} supported {good.mean():4.0%} of the plot; shown of it: " + ', '.join(said), flush=True)
