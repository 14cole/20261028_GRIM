"""Two channels measured with different steps and joined: the image of the coarser channel."""
import sys
import numpy as np, warnings
from isar_kit import *
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.datasets.grid import RcsGrid
warnings.simplefilter('ignore')
f1, f2 = np.arange(8, 12.001, .05), np.arange(8, 12.001, .1); a1, a2 = np.arange(-10, 10.001, .25), np.arange(-10, 10.001, .5)
def show(name, g, pol, **opt):
    for mode in ('coherent', 'composite'):
        try: out, _ = form_isar(g, polarization_index=pol, aperture_mode=mode, **opt)
        except Exception as e: print(f'{name} {mode}: refused: {str(e)[:200]}'); continue
        for b in out[:2]:
            X, Y, M = np.asarray(b['x_range']), np.asarray(b['y_range']), 20*np.log10(np.asarray(b['magnitude']) + 1e-9); W = M.copy(); big = []
            for _ in range(3):
                i, j = np.unravel_index(np.nanargmax(W), W.shape); big.append((round(float(X[i]), 2), round(float(Y[j]), 2), round(float(W[i, j]), 1))); W[np.ix_(abs(X - X[i]) < .2, abs(Y - Y[j]) < .2)] = -200
            print(f'{name} {mode}: {len(out)} image(s), area ±{b["supported_half_extent"][0]:.2f} by ±{b["supported_half_extent"][1]:.2f} m; strongest (x, y, dBsm): {big}; notes {[str(n)[:170] for n in b.get("isar_metadata_notes", [])]}; warnings {[str(w)[:200] for w in b.get("sampling_plan", {}).get("warnings", [])] if isinstance(b.get("sampling_plan"), dict) else [k for k in b if "plan" in k or "sampl" in k][:6]}')
def ch(az, f, pol, pts): return grid(az, 0., f, field_canon(pts, az, f), pols=(pol,))
far = [(.0, 1.1, 0., .3)]; side = [(1.0, .2, 0., .3)]; near = [(.3, .3, 0., .3)]
print('one file with the coarse frequencies:'); show('  VH alone, point at y=.3', ch(a1, f2, 'VH', near), 0)
print('frequency steps .05 (VV) and .1 GHz (VH), joined: the VH image')
J = RcsGrid.join_many(ch(a1, f1, 'VV', near), ch(a1, f2, 'VH', near)); show('  VH, point (.3, .3)', J, 1)
J = RcsGrid.join_many(ch(a1, f1, 'VV', far), ch(a1, f2, 'VH', far)); show('  VH, point (0, 1.1)', J, 1); show('  VV, point (0, 1.1)', J, 0)
print('azimuth steps .25 (VV) and .5 deg (VH), joined: the VH image')
J = RcsGrid.join_many(ch(a1, f1, 'VV', near), ch(a2, f1, 'VH', near)); show('  VH, point (.3, .3)', J, 1)
J = RcsGrid.join_many(ch(a1, f1, 'VV', side), ch(a2, f1, 'VH', side)); show('  VH, point (1.0, .2)', J, 1)
