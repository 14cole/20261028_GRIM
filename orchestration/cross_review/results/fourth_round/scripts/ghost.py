"""ghost.py: one strong target at (x, 0), even azimuth sweep whose stored positions are rounded. What does the image show inside its shown area?
The field is computed at the true, even angles. Printed: area, level at the target, strongest place farther than .25 m from the target inside the shown area."""
import sys, numpy as np
sys.argv = ['x', 'a', 'b', 'none']
from pathlib import Path
D = str(Path(__file__).resolve().parents[2] / 'second_round/scripts') + '/'
src = open(D + 'isar_mask_base.py').read().split("f = np.arange(8, 12.0001, .04)")[0]; exec(src)
from decimal import Decimal, ROUND_HALF_UP
from GRIM_Backend.isar import support
def half_up(v, d): return np.array([float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)) for x in v])
def go(title, at, a, ft, f, x, y=0., mode='coherent'):
    F = field_canon([(x, y, 0., 0.)], at - (at[0] + at[-1]) / 2, ft); mid = (at[0] + at[-1]) / 2
    d = grid(a, 0., f, F)
    img, band = mask_image(d, aperture_mode=mode)
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.array(band['magnitude'], float)
    sx, sy = band['supported_half_extent']; XX, YY = np.meshgrid(X, Y, indexing='ij')
    px, py = x, y
    if mode != 'coherent': c, s = np.cos(np.radians(mid)), np.sin(np.radians(mid)); px, py = c*x + s*y, -s*x + c*y
    inside = support.is_supported(X, Y, band['supported_area']['limits'], band['supported_area']['sector_degrees']) if 'supported_area' in band else (abs(XX) <= sx) & (abs(YY) <= sy)
    lev = peak(band, px, py, .1)[0]; m[~inside] = 0.; m[np.hypot(XX - px, YY - py) < .25] = 0.
    i, j = np.unravel_index(np.argmax(m), m.shape)
    print(f'{title:44s} area ±{sx:.2f} x ±{sy:.2f} m, target at ({px:+.2f},{py:+.2f}): {lev:+6.2f} dB; strongest elsewhere {20*np.log10(max(m[i, j], 1e-9)):6.1f} dB at ({X[i]:+.2f},{Y[j]:+.2f})', flush=True)
if __name__ == '__main__':
    fr = np.round(np.arange(9, 11.0001, .05), 9)
    for step, dec, n in ((.15, 1, 81), (1.5, 0, 21), (.25, 1, 61), (.35, 1, 41), (1/3, 1, 61), (.4, 1, 41)):
        t = step * (np.arange(n) - n // 2); half = C0 / (4 * 11e9 * np.radians(step))
        go(f'{step:.3g} deg exact, x=0', t, np.round(t, 6), fr, fr, 0.)
        go(f'{step:.3g} deg, {dec} decimals, x=0', t, half_up(t, dec), fr, fr, 0.)
        go(f'{step:.3g} deg, {dec} decimals (half even)', t, np.round(t, dec), fr, fr, 0.)
        go(f'{step:.3g} deg, {dec} decimals, x=.3 of the half', t, half_up(t, dec), fr, fr, .3 * half)
        go(f'{step:.3g} deg, {dec} decimals, x=.8 of the half', t, half_up(t, dec), fr, fr, .8 * half)
