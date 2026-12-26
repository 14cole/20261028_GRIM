"""GHOST finding 1: were a double cone and a cone with a flat base of a weak material accepted before the updates, and with what result?"""
import os, sys
sys.argv = sys.argv[:1]; exec(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'ghost_floor.py')).read().split("db = lambda")[0])
db = lambda f: 10*np.log10(4*np.pi*abs(f)**2 + 1e-30)
for name in ('bicone', 'cone'):
    p = [(round(a, 12), round(b, 12)) for a, b in SHAPES[name]]
    for n in (10, 14):
        for e in (1., 1.05):
            try: f, w = run(p, n, e); print(name, f'eps {e}, {n} panels per wavelength: strongest {db(f).max():.1f} dBsm, at 90 deg VV {db(f)[0, 3]:.1f} HH {db(f)[1, 3]:.1f}, warnings {w}', flush=True)
            except Exception as x: print(name, f'eps {e}, {n} panels per wavelength: {type(x).__name__}: {str(x)[:160]}', flush=True)
