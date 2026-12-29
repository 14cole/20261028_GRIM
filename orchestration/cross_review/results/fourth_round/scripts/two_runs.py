"""two_runs.py: two runs of one sector, the second a little later, stored with one decimal. One target of 0 dBsm. Field at the true azimuths. Shown area and what else is in it."""
import sys; from ghost import *
from ghost3 import cross
fr = np.round(np.arange(9.5, 10.5001, .025), 9)
if __name__ == '__main__':
    for step, off, dec, n in ((.75, .1, 1, 31), (1/3, .1, 1, 61), (.25, .1, 1, 81), (.7, .1, 1, 31), (1., .1, 1, 21)):
        a = step * (np.arange(n) - n // 2); t = np.sort(np.r_[a, a + off]); half = C0 / (4 * fr[-1] * 1e9 * np.radians(step))
        for name, st in (('true azimuths', np.round(t, 7)), (f'{dec} decimals', half_up(t, dec))):
            cross(f'{step:.3g} deg, 2nd run +{off:g}, {name}', t, st, fr, .5 * half)
        print(f'      right limit of one run ±{half:.2f} m; repeat at {.5*half - 2*half*fr[-1]/fr.mean():+.2f} m with {20*np.log10(np.cos(np.pi*off/step)):.1f} dB')
