"""Resonance from my own reference scans: (1) pole fit to far fields on alternate samples with held-out test, (2) comparison of the product polygon run with the smooth response at shifted frequencies."""
import sys, numpy as np
o = sys.argv[1]
for tag in ('near', 'wide'):
    f = np.load(o+'/scan-%s-f.npy' % tag); F = np.load(o+'/scan-%s.npy' % tag)   # (nf, 361, 2)
    x = f-f.mean()
    for ch, name in ((0, 'VV'), (1, 'HH')):
        Y = F[:, :-1, ch]; tr = np.arange(0, len(x), 2); te = np.arange(1, len(x), 2)
        def fit(p, deg, idx):
            # y(x) = r/(x-p) + poly(x): linear in r and poly coefficients for fixed p
            A = np.column_stack([1/(x[idx]-p)]+[x[idx]**k for k in range(deg+1)]); c, *_ = np.linalg.lstsq(A, Y[idx], rcond=None); return A, c
        def held(p, deg):
            _, c = fit(p, deg, tr); B = np.column_stack([1/(x[te]-p)]+[x[te]**k for k in range(deg+1)]); return abs(B@c-Y[te]).max()/abs(Y).max()
        def trainres(v, deg):
            p = complex(v[0], v[1]); A, c = fit(p, deg, tr); return np.linalg.norm(A@c-Y[tr])
        from scipy.optimize import minimize
        best = None
        for deg in (1, 2):
            cand = []
            span = x.max()-x.min()
            for x0 in np.linspace(x.min()-.2*span, x.max()+.2*span, 141):
                for y0 in np.geomspace(.01, 2., 40)*span: cand.append((trainres([x0, y0], deg), np.array([x0, y0])))
            f0, v0 = min(cand, key=lambda q: q[0]); r = minimize(trainres, v0, args=(deg,), method='Nelder-Mead', options=dict(xatol=1e-10, fatol=1e-18, maxiter=3000)); cand = [(r.fun, r.x)]
            fun, v = min(cand, key=lambda q: q[0]); p = complex(v[0], v[1])
            poly = np.polynomial.polynomial.polyfit(x[tr], Y[tr], deg+1); pe = abs(np.polynomial.polynomial.polyval(x[te], poly).T-Y[te]).max()/abs(Y).max()
            print('%s %s background degree %d: pole %.6f MHz, imag %.5f MHz, Q %.0f; held-out error %.2e (plain polynomial of equal size %.2e)' % (tag, name, deg, f.mean()+p.real, abs(p.imag), (f.mean()+p.real)/(2*abs(p.imag)), held(p, deg), pe))
    if tag == 'near':
        G = np.load(o+'/g-skewp1.npy'); G2 = np.load(o+'/g-fixed656.npy')
        for nm, g in (('328 P1', G), ('656 collinear P1', G2)):
            e = [abs(g[:, 0]-F[i, :, 0]).max()/abs(F[i, :, 0]).max() for i in range(len(f))]; i = int(np.argmin(e)); j = int(np.argmin(abs(f-1480)))
            print('product polygon %s (run at 1480 MHz) vs smooth VV response: at 1480 %.4f ; best match %.4f at %.3f MHz (shift %+.0f kHz)' % (nm, e[j], e[i], f[i], (f[i]-1480)*1e3))
