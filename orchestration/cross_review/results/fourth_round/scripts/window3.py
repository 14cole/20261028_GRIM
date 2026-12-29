"""window3.py: what does the ISAR tab itself say and show? (1) 25 MHz steps stored in GHz with 2 decimals (half up); (2) .15 deg stored with 1 decimal; (3) two runs of 1/3 deg, .1 deg apart, 1 decimal; (4) .15 deg, 1 decimal, one look missing. One target of 0 dBsm at (.3, .4)."""
import sys
from isar_gui import *
from isar_kit import *
from decimal import Decimal, ROUND_HALF_UP
def hu(v, d): return np.array([float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)) for x in v])
P = [(.3, .4, 0., .3)]; f = np.round(np.arange(9.8, 10.2001, .01), 9); a1 = np.round(np.arange(-5, 5.01, .25), 6); t = 8 + .025*np.arange(161); q = .15*np.arange(-40, 41); r3 = np.arange(-30, 31)/3; r = np.sort(np.r_[r3, r3 + .1])
def add4(name, at, a, ft, ff): add(name, grid(a, 0., ff, field_canon(P, at, ft)))
add4('25 MHz exact', a1, a1, t, np.round(t, 9)); add4('25 MHz, GHz with 2 decimals', a1, a1, t, hu(t, 2)); add4('.15 deg exact', q, np.round(q, 9), f, f); add4('.15 deg, 1 decimal', q, hu(q, 1), f, f); add4('two runs of 1/3 deg, 1 decimal', r, hu(r, 1), f, f)
qs = hu(q, 1); gaps = [i for i in range(10, 70) if round(qs[i+1] - qs[i-1], 6) >= .3 and round(qs[i+2]-qs[i+1], 6) <= .11]; k = np.ones(len(q), bool); k[gaps[0] if gaps else 33] = False
add4('.15 deg, 1 decimal, one look missing', q[k], qs[k], f, f); q2 = .25*np.arange(-24, 25); k2 = np.ones(len(q2), bool); k2[21] = False; add4('.25 deg, 1 decimal, one look missing', q2[k2], hu(q2, 1)[k2], f, f)
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
for n_ in range(7):
    rows(n_); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0]); window._isar_meshes = []
    window.btn_isar_image.click(); p.pump(ready, what='image'); p.pump()
    band = window._isar_meshes[0]._grim_image_record.metadata['band'] if window._isar_meshes else None
    print('==', window.table.item(n_, 0).text(), '| images:', len(window._isar_meshes), '| status:', status()[:700], flush=True)
    window.grab().save(f'win3_{n_}.png')
p.problems.clear(); p.finish()
