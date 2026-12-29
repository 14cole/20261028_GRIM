import sys
from isar_gui import *
from isar_kit import *
P = [(.3, .4, 0., .3)]; f = np.round(np.arange(9.5, 10.5001, .02), 9); q = 7.05 + .25*np.arange(41); a = np.round(q, 1)
from GRIM_Backend.isar.geometry import aperture_bands
i = next(i for i in range(8, 33) if len(aperture_bands(range(40), np.delete(a, i))[0]) > 1); k = np.ones(41, bool); k[i] = False; F = field_canon(P, q - q.mean(), f)
add('all looks', grid(a, 0., f, F)); add('one look missing', grid(a[k], 0., f, F[k])); add('one look missing, true azimuths', grid(np.round(q[k], 6), 0., f, F[k])); print('left out', a[i], 'neighbors', a[i-2:i+3])
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
for n_ in range(3):
    rows(n_); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0]); window._isar_meshes = []
    window.btn_isar_image.click(); p.pump(ready, what='image'); p.pump(); s = status()
    print('==', window.table.item(n_, 0).text(), '| images:', len(window._isar_meshes), '|', s[:90], '...', s[s.find('nominal'):][:260], flush=True)
p.problems.clear(); p.finish()
