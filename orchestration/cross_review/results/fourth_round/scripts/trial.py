"""trial.py: (1) the same samples imaged at the stored, rounded positions and at the even sweep that fits them best; (2) what Exclude leaves of the one target."""
import sys; from ghost import *
az = np.round(np.arange(-3, 3.001, .1), 6)
def fit(v): n = np.arange(len(v)); s, a = np.polyfit(n, v, 1); return a + s * n
def one(title, at, a, ft, f, x, y, axis):
    F = field_canon([(x, y, 0., 0.)], at, ft); out = []
    for tag, aa, ff in (('stored', a, f), ('even fit', fit(a) if axis == 'x' else a, fit(f) if axis == 'y' else f)):
        img, band = mask_image(grid(aa, 0., ff, F), aperture_mode='coherent'); X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.array(band['magnitude'], float); sx, sy = band['supported_half_extent']
        XX, YY = np.meshgrid(X, Y, indexing='ij'); near = (np.abs(XX - x) < .25) if axis == 'x' else (np.abs(YY - y) < .25); m[near | (np.abs(XX) > sx) | (np.abs(YY) > sy)] = 0.
        if axis == 'x': m[np.abs(YY - y) > .1] = 0.
        i, j = np.unravel_index(np.argmax(m), m.shape); h = .3; v = [(x-h, y-h), (x+h, y-h), (x+h, y+h), (x-h, y+h)]
        E = np.asarray(finish_cut(img, v, include=False, name='e')[1].rcs)[:, 0, :, 0] / np.sqrt(4*np.pi); s = (slice(len(at)//6, -len(at)//6), slice(len(ft)//6, -len(ft)//6))
        out.append(f'{tag}: shown ±{sx if axis == "x" else sy:.2f} m, next {20*np.log10(max(m[i, j], 1e-9)):6.1f} dB at ({X[i]:+.2f},{Y[j]:+.2f}), Exclude leaves {20*np.log10(np.linalg.norm(E[s])/np.linalg.norm(F[s])):6.1f} dB')
    print(f'{title:36s} ' + ' | '.join(out), flush=True)
fr = np.round(np.arange(9.5, 10.5001, .02), 9); t = 8 + .025 * np.arange(161); q = .15 * np.arange(-40, 41); r = np.arange(-30, 31) / 3
one('25 MHz, exact', az, az, t, np.round(t, 9), 0., .6, 'y'); one('25 MHz, GHz 2 decimals half up', az, az, t, half_up(t, 2), 0., .6, 'y'); one('25 MHz, GHz 2 decimals np.round', az, az, t, np.round(t, 2), 0., .6, 'y')
one('.15 deg, exact', q, np.round(q, 9), fr, fr, .55, 0., 'x'); one('.15 deg, 1 decimal half up', q, half_up(q, 1), fr, fr, .55, 0., 'x'); one('1/3 deg, 1 decimal', r, np.round(r, 1), fr, fr, .4, 0., 'x')
