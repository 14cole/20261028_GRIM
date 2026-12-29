"""Exact file: three alternating passes of which one is missing (offsets 0 and 1/3 of a pass's step). argv: step x"""
import sys, numpy as np
from kit import *
st, x0 = float(sys.argv[1]), float(sys.argv[2]); az = np.sort(np.round(np.r_[np.arange(-6, 6.001, st), np.arange(-6 + st/3, 6.001, st)], 9)); f = np.round(np.linspace(9, 11, 41), 9)
F = field([(x0, 0., 0.)], az, f); b = image(grid(az, 0., f, F), aperture_mode='coherent')[0]
l = level(b, x0, 0., .1); lim = b['supported_area']['limits']
print('steps', dict(zip(*[v.tolist() for v in np.unique(np.round(np.diff(az), 6), return_counts=True)])), 'target at %.2f m: %.2f dB at x=%.3f; strongest elsewhere %.1f dB; shown to %.2f m' % (x0, l[0], l[1], highest_elsewhere(b, [(x0, 0.)], .3, .3)[0], lim[0]))
