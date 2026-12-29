"""Frequencies in even ratios (logarithmic sweep) stored with DEC decimals (GHz), azimuth exact. argv: lo hi n dec y"""
import sys, numpy as np
from kit import *
lo, hi, n, dec, y0 = [float(v) for v in sys.argv[1:6]]
tf = np.geomspace(lo, hi, int(n)); f = np.round(tf, int(dec)); az = np.linspace(-6, 6, 49)
F = field([(0.0, y0, 0.)], az, tf)
print('steps stored', np.unique(np.round(np.diff(f)*1e3, 3), return_counts=True))
for label, G in (('exact', tf), ('stored', f)):
    for recon in ('auto', 'fast'):
        b = image(grid(az, 0., G, F), reconstruction=recon, aperture_mode='coherent')[0]
        X, Y = np.asarray(b['x_range']), np.asarray(b['y_range']); m = np.asarray(b['magnitude']); i = abs(X).argmin(); cut = 20*np.log10(np.maximum(m[max(0, i-4):i+5].max(axis=0), 1e-9)); lim = b['supported_area']['limits'][1]
        k = (abs(Y) <= lim) & (abs(Y - y0) > .12)
        print('%-7s %-5s target %7.2f dB at y=%.3f; strongest elsewhere at x=0 inside the shown area %7.2f dB at y=%.3f; shown to %.3f m' % (label, recon, *np.array(level(b, 0, y0, .06))[[0, 2]], cut[k].max(), Y[k][cut[k].argmax()], lim))
