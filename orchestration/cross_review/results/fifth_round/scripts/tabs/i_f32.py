"""Image of a 32-bit file from 340 deg on with one look missing: argv start step n decimals missing"""
import sys, numpy as np
from kit import *
a0, st, n, d, k = [float(v) for v in sys.argv[1:6]]; t = a0 + st*np.arange(int(n)); keep = np.arange(int(n)) != int(k); t = t[keep]; f = np.round(np.linspace(9, 11, 41), 9)
mid = t.mean(); F = field([(.4, .2, 0.)], t - mid, f)
for label, A in (('exact', t), ('rounded, 64 bit', np.round(t, int(d))), ('rounded, 32 bit', np.round(t, int(d)).astype(np.float32).astype(float))):
    bands = image(grid(A, 0., f, F))
    print('%-16s %d image(s): ' % (label, len(bands)), '; '.join('az %.2f..%.2f, peak %.2f dB, cross resolution %s' % (np.min(b['az_values']), np.max(b['az_values']), 20*np.log10(np.asarray(b['magnitude']).max()), np.round(b.get('cross_resolution') or 0, 4)) for b in bands))
