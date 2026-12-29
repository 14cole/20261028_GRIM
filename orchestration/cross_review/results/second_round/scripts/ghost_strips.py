"""Thin dielectric layers (TYPE 1, thin_dielectric) of a checkout against real slabs (TYPE 3) and, for closed shells, against the exact series.
ghost_strips.py x strips FIRST LAST | shells | solvers | orders     (cases 0 to 9 of strips)     Errors: largest complex difference over the largest value of the reference, in %."""
import sys, time
from ghost_kit import *
ang = [0., 10., 17., 30., 45., 60., 75., 90.]; which = sys.argv[2]
def die(eps, mu=1.): eps, mu = complex(eps), complex(mu); return f'1 {eps.real:g} {eps.imag:g} {mu.real:g} {mu.imag:g}'
def strip(w, t, eps, mu=1., n=0): return snapshot([(f'1 {n} 10 0 0', np.array([[-w / 2, 0], [w / 2, 0]]), False)], f'10 thin_dielectric {t:g} 1', die(eps, mu))
def slab(w, t, eps, mu=1., n=-40): return snapshot([(f'3 {n} 0 1 0', np.array([[-w / 2, -t / 2], [-w / 2, t / 2], [w / 2, t / 2], [w / 2, -t / 2]]), True)], '', die(eps, mu))
off = lambda a, b: [100 * np.abs(a[p] - b[p]).max() / np.abs(b[p]).max() for p in ('VV', 'HH')]
began = time.time(); refusals = {}
def table(name, rows):
    a = np.array(rows); print(f'{name:58s} VV worst {np.nanmax(a[:, 0]):6.2f} median {np.nanmedian(a[:, 0]):5.2f} | HH worst {np.nanmax(a[:, 1]):6.2f} median {np.nanmedian(a[:, 1]):5.2f} | refused {int(np.isnan(a[:, 0]).sum())} of {len(a)}', flush=True)
def one(f, layer, ref, *kind):
    try: return off(mono(layer, float(f), ang, *kind), ref)
    except Exception as exc: refusals.setdefault(str(exc)[:60], []).append(f); return [np.nan, np.nan]
if which == 'strips':
    for w, t, eps, mu, fs in ((.15, .5e-3, 4.2 - .04j, 1., np.arange(3.3, 3.81, .05)), (.1, .25e-3, 2.8, 1., np.arange(8., 13.1, .5)), (.06, .5e-3, 4.2, 1., np.arange(2., 6.6, .5)), (.12, .5005e-3, 2., 1., [.8, 1., 1.2]),
                              (.1, .4e-3, 3., 2.5 - .3j, np.arange(2., 8.1, .6)), (.1, .4e-3, 9. - 4.j, 1., np.arange(2., 8.1, .6)), (.1, .4e-3, 1.5, 4., np.arange(2., 8.1, .6)), (.1, .4e-3, .6, 1., np.arange(2., 8.1, 1.)), (.08, 1e-3, 3.4 - .02j, 1., np.arange(2., 6.1, .5)))[int(sys.argv[3]):int(sys.argv[4])]:
        refs = {f: mono(slab(w, t, eps, mu), float(f), ang, 'dense', 2) for f in fs}
        for n in (0, -156): table(f'{1e3 * w:g} x {1e3 * t:g} mm, eps {eps}, mu {mu}, N {n}', [one(f, strip(w, t, eps, mu, n), refs[f]) for f in fs])

if which == 'shells':
    for r, t, eps, mu in ((.04, .4e-3, 2.5, 3. - .2j), (.04, .4e-3, 1.5, 4.)):
        for n in (0,):
            rows = []
            for f in np.arange(1., 6.1, 1.):
                layer = snapshot([(f'1 {n} 10 0 0', circle(r, 360), True)], f'10 thin_dielectric {t:g} 1', die(eps, mu)); exact = {p: layered([r - t / 2, r + t / 2], [(eps, mu)], (1., 1.), f, p, 0.) for p in ('VV', 'HH')}
                try: got = mono(layer, float(f), [0.]); rows.append([100 * abs(abs(got[p][0]) - abs(exact[p][0])) / abs(exact[p][0]) for p in ('VV', 'HH')])
                except Exception as exc: print('   refused', f, str(exc)[:110]); rows.append([np.nan] * 2)
            table(f'ring {2e3 * r:g} mm wide, {1e3 * t:g} mm thick, eps {eps}, mu {mu}, N {n}', rows)
if which in ('solvers', 'orders'):
    w, t, eps = .15, .5e-3, 4.2 - .04j; fs = (3.4, 3.52, 3.6, 3.75); refs = {f: mono(slab(w, t, eps), f, ang, 'dense', 2) for f in fs}
    for mu in (1., 2.5 - .3j):
        refs = {f: mono(slab(w, t, eps, mu), f, ang, 'dense', 2) for f in fs}
        for kind in ((('dense', 1), ('h', 1), ('fmm', 1)) if which == 'solvers' else (('dense', 1), ('dense', 2), ('dense', 3))):
            for n in (0, -156): table(f'mu {mu}, {kind[0]}, order {kind[1]}, N {n}', [one(f, strip(w, t, eps, mu, n), refs[f], *kind) for f in fs])
for why, at in refusals.items(): print('   refused:', why, 'at', sorted({round(float(f), 3) for f in at}))
print(f'{time.time() - began:.0f} s')
