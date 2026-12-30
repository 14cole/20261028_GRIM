"""knots.py CHECKOUT: how closely a coating file must be sampled. FREDDY's impedance of a few usual coatings on metal, on rows some GHz apart, interpolated in a straight line as GRIM does, against the impedance at the frequency itself: error of a flat plate's return seen straight on, 2 to 18 GHz."""
import sys, numpy as np, warnings; warnings.simplefilter('ignore')
tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST', tree+'/tools/FREDDY']; eta = 376.730313668; c0 = 299792458.
def Z(f, layers):
    z = np.zeros(len(f), complex)
    for eps, mu, d in reversed(layers): g = 1j*2*np.pi*f*1e9/c0*np.sqrt(eps*mu); w = np.sqrt(mu/eps); t = np.tanh(g*d); z = w*(z+w*t)/(w+z*t)
    return z
coats = {'magnetic, 0.04 in': [(12-.3j, 2-1.2j, .001016)], 'magnetic, 0.1 in': [(12-.3j, 2-1.2j, .00254)], 'dielectric, 0.1 in': [(3-.3j, 1, .00254)], 'dielectric, 0.25 in': [(3-.3j, 1, .00635)], 'two layers, 0.35 in': [(2.1-.03j, 1, .004), (4-.8j, 1.4-.25j, .005)], 'foam absorber, 0.5 in': [(1.6-.8j, 1, .0127)]}
f = np.linspace(2, 18, 3201)
for name, layers in coats.items():
    true = Z(f, layers); r = lambda z: 20*np.log10(np.maximum(np.abs((1-z)/(1+z)), 1e-6)); out = []
    for step in (.1, .25, .5, 1., 2.):
        knots = np.arange(2, 18.001, step); zk = Z(knots, layers); got = np.interp(f, knots, zk.real)+1j*np.interp(f, knots, zk.imag); e = np.abs(r(got)-r(true)); strong = r(true) > -20; out.append(f'{step:g} GHz: {e[strong].max():.2f} dB')
    print(f'{name:24s}', '  '.join(out))
