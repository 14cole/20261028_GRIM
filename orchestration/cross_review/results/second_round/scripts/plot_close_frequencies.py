"""Two files with two frequencies closer than the 1 kHz (or two angles closer than the tolerance) by which GRIM matches: which looks does Align or Coherent subtract take?  plot_close_frequencies.py CHECKOUT"""
import sys, warnings; warnings.simplefilter('ignore')
from pathlib import Path
import numpy as np
tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]
from GRIM_Backend.datasets.grid import RcsGrid
def make(freqs, unit='GHz', az=(0., 10., 20.)):
    f = np.asarray(freqs, float); rcs = np.zeros((len(az), 1, len(f), 1), complex)
    rcs[:, 0, :, 0] = np.exp(1j*2*np.pi*(np.round(f/{'GHz': 1., 'MHz': 1e3, 'Hz': 1e9}[unit]*1e9) % 1e6)/1e6*.9 + 1j*np.asarray(az)[:, None]*.01)*np.sqrt(1. + np.arange(len(f)))[None]     # the level names the row
    return RcsGrid(list(az), [0.], f, ['VV'], rcs, units=dict(azimuth='deg', elevation='deg', frequency=unit, rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'))
half = 10. + 5e-7
cases = {'close pair in the first file only': ([10., half, 11.], [half, 11.]), 'close pair in both': ([10., half, 11.], [10., half, 11.]), 'close pair in the second only': ([half, 11.], [10., half, 11.]), 'chain of three': ([10., 10+5e-7, 10+1e-6, 11.], [10+5e-7, 10+1e-6, 11.])}
for name, (a, b) in cases.items():
    A, B = make(a), make(b)
    try: got = A.align_to(B, 'intersect'); rows = [int(round(abs(v)**2)) - 1 for v in np.asarray(got.rcs)[0, 0, :, 0]]; want = [int(np.argmin(np.abs(np.asarray(a) - v))) for v in np.asarray(got.frequencies)]
    except ValueError as e: print(name, 'refused', e); continue
    print(f'{name}: frequencies {[f"{v:.7f}" for v in np.asarray(got.frequencies)]} from rows {rows} of {[f"{v:.7f}" for v in a]}, closest rows {want}', '' if rows == want else 'WRONG ROW')
