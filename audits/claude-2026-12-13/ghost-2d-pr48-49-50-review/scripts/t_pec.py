"""PR 48: PEC circle (radius 1 m) inside a circular impedance sheet (radius 1.6 m) vs my analytic series, at and near interior resonances."""
import sys, numpy as np
from gh import run; import ref
from scipy.special import jn_zeros, jnp_zeros
roots = {'main': sys.argv[1], 'p48': sys.argv[2]}; C0 = 299792458.
ang = [0., 37., 121.]; zs = 120-35j; N = 256; Ns = 384
sc = lambda n: np.sqrt(2*np.pi/(n*np.sin(2*np.pi/n)))
fr = [('off-resonance', .08e9), ('TM J0 zero (interior Dirichlet)', jn_zeros(0, 1)[0]*C0/(2*np.pi*sc(N))), ('TM J1 zero', jn_zeros(1, 1)[0]*C0/(2*np.pi*sc(N))),
      ('TE J1\' zero (interior Neumann)', jnp_zeros(1, 1)[0]*C0/(2*np.pi*sc(N))), ('TE J0\' zero', jnp_zeros(0, 1)[0]*C0/(2*np.pi*sc(N)))]
for cw in (True, False):
    text = ref.circles_text(N, Ns, sc(N), 1.6*sc(Ns), 1+0j, 1+0j, zs, pec=True, sheet_cw=cw)
    for name, f in fr:
        ex = {te: ref.concentric(f, 1., 1.6, 1, 1, zs, te, np.zeros(1), core='pec')[0] for te in (True, False)}
        for tag, root in roots.items():
            for backend in ('dense', 'compressed'):
                r = run(root, text, f/1e9, ang, backend=backend, env={'GHOST_HMATRIX_MIN_UNKNOWNS': '1'})
                if r.get('error'): print(tag, backend, r['error'][:200]); continue
                print('sheet %s | %-32s %.6f GHz | %-4s %-10s %-12s cond %.2e | VV %.2e HH %.2e' % ('cw ' if cw else 'ccw', name, f/1e9, tag, backend, r['linear_backend'], r['condition_est_max'],
                      np.max(abs(r['VV'][0]-ex[True]))/abs(ex[True]), np.max(abs(r['HH'][0]-ex[False]))/abs(ex[False])), flush=True)
