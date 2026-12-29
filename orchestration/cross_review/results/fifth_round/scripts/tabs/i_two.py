"""One target, exact file of two runs with an offset: what each version shows with each reconstruction."""
import sys, numpy as np
from kit import *
step, off, n, f0, fst, nf, x0, y0 = [float(v) for v in sys.argv[1:9]]
a = np.arange(int(n))*step - (n-1)*step/2; az = np.round(np.sort(np.r_[a, a + off]), 9); f = np.round(f0 + fst*np.arange(int(nf)), 9)
even = np.linspace(az[0], az[-1], len(az))
for recon in ('auto', 'accurate', 'fast'):
    for label, A in (('two runs', az), ('really even', even)):
        b = image(grid(A, 0., f, field([(x0, y0, 0.)], A, f)), reconstruction=recon, aperture_mode='coherent')[0]
        lv = level(b, x0, y0, .1); hi = highest_elsewhere(b, [(x0, y0)], .15, .4)
        print('%-9s %-12s target %7.2f dB at (%.3f, %.3f), strongest elsewhere %7.2f dB at (%.2f, %.2f), limits %s' % (recon, label, *lv, *hi, np.round(b['supported_area']['limits'], 3)))
