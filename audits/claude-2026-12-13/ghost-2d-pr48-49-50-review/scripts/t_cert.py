"""Production mesh-certified results vs extrapolated FEM references; plus fixed-mesh series for high-contrast cases."""
import sys, glob, pickle, numpy as np
P49 = sys.argv[1]; resdir = sys.argv[2]; ref = pickle.load(open(sys.argv[3], 'rb'))
sys.path.insert(0, P49)
from cert import load
from gh import run; from scene import ghost_text
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
def db(a, b): return np.max(abs(20*np.log10(abs(a)/abs(b))))
print('case | channel | certified-vs-reference (of peak) | max dB error | GHOST base-fine delta | GHOST estimated published error | ratio true/estimated | base panels, degree')
for f in sorted(glob.glob(resdir + '/**/*.grim', recursive=True)):
    name = f.split('GHz_')[-1][:-5]; amp, meta = load(f); mc = meta['metadata']['mesh_convergence']['channels']
    for pol, te in (('VV', True), ('HH', False)):
        r = ref[name, te, 'inf']; c = mc[pol]; e = rel(amp[pol], r)
        est = c.get('estimated_published_complex_max_normalized')
        print('%-3s %s  true %.2e  dB %.4f  delta %.2e  estimated %.2e  true/est %.1f   panels %s P%s  passed=%s' % (name, pol, e, db(amp[pol], r), c.get('complex_max_normalized'), est, e/est,
              c.get('base_panel_count'), c.get('base_polynomial_degree'), meta['metadata']['mesh_convergence'].get('passed', meta['metadata']['mesh_convergence'].get('certified'))))
if len(sys.argv) > 4:
    B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
    def mat(b, eps, mu): return b[:4] + (eps, mu)
    cases = {
             'Y100': dict(bodies=[mat(B0, 100+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)]), 'Zl': dict(bodies=[mat(B0, 4-20j, 1+0j), B1], sheets=[(-.045, .055, Z)])}
    ANG = [7., 46., 84., 171., 217.]
    for name, c in cases.items():
        prev = None
        for n, deg in ((16, 1), (64, 1), (32, 2), (32, 3)):
            r = run(P49, ghost_text(n=n, ys=0., **c), 1., ANG, degree=deg)
            if r.get('error'): print(name, n, deg, r['error'][:200]); continue
            v, h = r['VV'][0], r['HH'][0]
            print('%s fixed mesh P%d n=%-3d dofs %-5d cond %.1e | TE/VV vs ref %.2e (change from previous row %.1e) | TM/HH vs ref %.2e' % (name, deg, n, r['dense_largest_system'], r['condition_est_max'],
                  rel(v, ref[name, True, 'inf']), rel(v, prev) if prev is not None else float('nan'), rel(h, ref[name, False, 'inf'])), flush=True)
            prev = v
