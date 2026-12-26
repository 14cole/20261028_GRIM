"""GHOST finding 1 on bodies of 1.6 by 2 wavelengths: ghost_big.py SHAPE EPS, against 40 panels per wavelength."""
import os, sys, time
shape, e = sys.argv[1], float(sys.argv[2]); sys.argv = sys.argv[:1]
exec(open(os.path.join(os.path.dirname(os.path.realpath(__file__)), 'ghost_floor.py')).read().split("db = lambda")[0])
db = lambda f: 10*np.log10(4*np.pi*abs(f)**2 + 1e-30)
p = [(round(a, 12), round(b, 12)) for a, b in SHAPES[shape]]; t0 = time.time(); ref, _ = run(p, 40, e)
print(f'{shape}, eps {e}, 40 panels per wavelength: VV {np.round(db(ref)[0], 1).tolist()} [{time.time()-t0:.0f} s]', flush=True)
for n in (10, 14, 20, 30):
    f, w = run(p, n, e); print(f'  {n}: VV {np.round(db(f)[0], 1).tolist()} largest error {100*abs(f-ref).max()/abs(ref).max():.1f} % of the peak, strongest off by {db(f).max()-db(ref).max():+.2f} dB{" WARNED" if w else ""} [{time.time()-t0:.0f} s]', flush=True)
