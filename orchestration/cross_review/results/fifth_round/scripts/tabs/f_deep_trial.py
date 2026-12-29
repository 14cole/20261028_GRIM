"""Absorbers that are good as drawn (sheets on spacers), tolerances for each layer, FREDDY's default 64 samples: worst reflection of the whole band as Verify and Inverse Design judge it, against my own search. argv: seed seconds pmin pmax"""
import sys, time, numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial
from ibc.worst_case import LayerBox, Scattering, highest_of_grid
from ibc.tolerance_analysis import PreparedStudy, Parameter
from ibc.robust_design import bound_scenarios
from f_layer2 import own, search, INCH
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); lo, hi = int(sys.argv[3]), int(sys.argv[4])
rows = []; worst = []
while time.time() < end:
    f = np.sort(rng.uniform(4, 16, 1))[0]*np.array([.8, .9, 1., 1.1, 1.2]); ang = float(rng.choice([0, 0, 30, 45])); pol = str(rng.choice(['te', 'tm'])); best = None
    nl = int(rng.integers(2, 5))
    for _ in range(250):                                    # a good nominal design
        stack = []
        for i in range(nl):
            stack.append(('sheet', float(np.exp(rng.uniform(np.log(150), np.log(2500))))))
            e = float(rng.choice([1.05, 1.1, 2.2, 3., 4.4])); stack.append((float(.2998/f[2]/4/np.sqrt(e)*rng.uniform(.6, 1.2)), complex(e, -e*rng.choice([0, .002, .02])), 1+0j))
        v = max(own(stack, [], np.zeros((1, 0)), x, ang, pol)[0] for x in f)
        if best is None or v < best[0]: best = (v, stack)
    nominal, stack = best
    layers, par, params = [], [], []
    for i, s in enumerate(stack):
        if s[0] == 'sheet':
            layers.append(LoadedLayer(0., False, 0., None, None, True, s[1])); b = float(rng.choice([5, 10, 20])); params.append(Parameter(i, 'sheet_resistance', b, '%', 'Uniform', '', 0.)); par.append((i, 'sheet_resistance', s[1]*b/100))
        else:
            layers.append(LoadedLayer(s[0], False, 0., ConstantMaterial(s[1], s[2]), None))
            for key, nom, share in (('thickness', s[0]/INCH, 1), ('eps_real', s[1].real, .8), ('eps_imag', -s[1].imag, .4)):
                if nom > 0 and rng.random() < share: b = float(rng.choice([2, 5, 10])); params.append(Parameter(i, key, b, '%', 'Uniform', '', 0.)); par.append((i, key, nom*b/100))
    p = len(par)
    if not lo <= p <= hi: continue
    st = PreparedStudy(layers, list(f), [ang], [pol], params); sc = bound_scenarios(64, p, 12345)
    ev = Scattering(list(f), [ang], pol, LayerBox(st, sc)); from scipy.stats import qmc
    signs = np.sign(2*qmc.Sobol(p, scramble=True, seed=1).random_base2(9) - 1); v, point, place = highest_of_grid(ev, np.vstack((sc, signs)))
    fixed = max(st.response(x)[0, 0].max() for x in sc)
    got = [search(lambda X: own(stack, par, X, x, ang, pol), p, rng) for x in f]; k = int(np.argmax([g[0] for g in got])); mine, at = got[k]
    grim = float(ev(np.array([k]), np.asarray(at)[None, None, :])[0, 0])
    rows.append((p, mine - max(v, fixed), max(v, fixed) - fixed, nominal))
    if grim - max(v, fixed) > .05: worst.append((grim - max(v, fixed), grim, max(v, fixed), fixed, nominal, p, f[k], ang, pol, np.round(at, 2).tolist()))
r = np.array(rows); print('designs %d, tolerances %d to %d, nominal %.1f to %.1f dB: missed > 0.02 dB in %d, > 0.1 in %d, > 0.5 in %d, largest %.2f dB; the search raises the fixed cases by up to %.2f dB' % (len(r), r[:, 0].min(), r[:, 0].max(), r[:, 3].min(), r[:, 3].max(), (r[:, 1] > .02).sum(), (r[:, 1] > .1).sum(), (r[:, 1] > .5).sum(), r[:, 1].max(), r[:, 2].max()))
for w in sorted(worst, key=lambda w: -w[0])[:5]: print('  missed %.2f dB: really %.2f, said %.2f, fixed cases %.2f, nominal %.2f; %d tolerances, %.2f GHz %g deg %s' % w[:9], 'corner' if all(abs(abs(x) - 1) < .01 for x in w[9]) else w[9])
