"""Az vs Range and ISAR of the same file whose frequencies are rounded. argv: f0 step(GHz) nf decimals y"""
import sys, numpy as np
from kit import *
from GRIM_Backend.plotting.requests import PlotRequest, PlotPlan
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
f0, st, nf, dec, y0 = [float(v) for v in sys.argv[1:6]]
tf = f0 + st*np.arange(int(nf)); f = np.round(tf, int(dec)); az = np.arange(-3, 3.01, .25); F = field([(0., y0, 0.)], az, tf)
for label, G in (('exact', tf), ('stored', f)):
    d = grid(az, 0., G, F)
    r = prepare_azimuth_range(PlotRequest('az_vs_range', d, (PlotPlan('a', d, (range(len(az)), [0], range(len(G)), [0])),), options=dict(window='Hanning', unit_name='m', unit_scale=1.0)))
    p = r.items[0]; y = np.asarray(p['range_axis']); m = np.asarray(p['display'])[len(az)//2]; k = abs(y - y0) > .25; i = np.nanargmax(np.where(k, m, -np.inf))
    b = image(d, aperture_mode='coherent')[0]; lim = b['supported_area']['limits'][1]
    e = highest_elsewhere(b, [(0., y0)], .4, .25)
    print('%-7s Az vs Range: target %6.2f dB, strongest elsewhere %6.2f dB at %.2f m (axis to %.2f m) | ISAR: target %6.2f dB, strongest elsewhere %6.2f dB at (%.2f, %.2f), shown to %.2f m' % (label, m[abs(y-y0) < .1].max(), m[i], y[i], y.max(), level(b, 0, y0, .1)[0], *e, lim))
