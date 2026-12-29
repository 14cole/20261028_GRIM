"""Absorbers that are good as drawn (sheets on spacers), tolerances for each layer, FREDDY's default 64 samples: worst reflection of the whole band as Verify and Inverse Design judge it, against my own search. argv: seed seconds pmin pmax"""
import sys, time, numpy as np
from ibc.compute import LoadedLayer, ConstantMaterial
from ibc.worst_case import LayerBox, Scattering, highest_of_grid
from ibc.tolerance_analysis import PreparedStudy, Parameter
from ibc.robust_design import bound_scenarios
from f_layer2 import own, search, INCH
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); lo, hi = int(sys.argv[3]), int(sys.argv[4])
from ibc.compute import LayerConfig, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.robust_design import verify_candidates
from ibc.ui_options import INVERSE_SCORE_ROBUST
OFF = UncertaintyConfig(False, 0., 0., 0.)
def pages(stack, params, f, ang, pol, limit):
    tol = lambda i: {q.key: dict(bound=q.bound, units='%', distribution='Uniform', group='', loading=0.) for q in params if q.layer == i}
    cfgs = [LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=s[1], inv_rs_min=s[1], inv_rs_max=s[1], inv_rs_accuracy=1., tolerances=tol(i)) if s[0] == 'sheet' else
            LayerConfig(s[0]/INCH, False, '', '', 0., material_source='constant', inv_t_min_in=s[0]/INCH, inv_t_max_in=s[0]/INCH, inv_t_accuracy_in=.01, constant_eps_real=s[1].real, constant_eps_imag=s[1].imag, constant_mu_real=1., constant_mu_imag=0., tolerances=tol(i)) for i, s in enumerate(stack)]
    f = [float(x) for x in f]
    (c, _m, _f, _s), done = run_inverse_search(InverseSearchRequest(cfgs, f, [ang], pol, OFF, INVERSE_SCORE_ROBUST, None, DesignGrid(cfgs), 1, 't', 0., 0., limit, None), stop_requested=lambda: False, progress=lambda *_: None)
    v = verify_candidates(cfgs, c, f, [ang, ang + .001], pol, OFF, limit, None, continuous=False)['candidates'][0]
    return c[0].score_db, v['worst_margin_db']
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
    ev = Scattering(list(f), [ang], pol, LayerBox(st, sc)); v, point, place = highest_of_grid(ev, sc)
    fixed = max(st.response(x)[0, 0].max() for x in sc)
    got = [search(lambda X: own(stack, par, X, x, ang, pol), p, rng) for x in f]; k = int(np.argmax([g[0] for g in got])); mine, at = got[k]
    grim = float(ev(np.array([k]), np.asarray(at)[None, None, :])[0, 0])
    rows.append((p, mine - max(v, fixed), max(v, fixed) - fixed, nominal))
    if grim - max(v, fixed) > .4:
        limit = float(np.floor(2*max(v, fixed) + 2)/2)
        try: g, m = pages(stack, params, f, ang, pol, limit); print('limit %.1f dB: Inverse Design says gap %+.2f dB (worst %.2f), Verify margin %+.2f dB (worst %.2f); really %.2f dB at %s (nominal %.2f, %d tolerances)' % (limit, g, limit + g, m, limit - m, grim, np.round(at, 2).tolist(), nominal, p)); print('    ', [('sheet', round(s[1], 1)) if s[0] == 'sheet' else (round(s[0]*1e3, 3), complex(np.round(s[1], 4))) for s in stack], [(q.layer, q.key, q.bound) for q in params], np.round(f, 4).tolist(), ang, pol)
        except Exception as e: print(type(e).__name__, str(e)[:300])
    if grim - max(v, fixed) > .05: worst.append((grim - max(v, fixed), grim, max(v, fixed), fixed, nominal, p, f[k], ang, pol, np.round(at, 2).tolist()))
r = np.array(rows); print('designs %d, tolerances %d to %d, nominal %.1f to %.1f dB: missed > 0.02 dB in %d, > 0.1 in %d, > 0.5 in %d, largest %.2f dB; the search raises the fixed cases by up to %.2f dB' % (len(r), r[:, 0].min(), r[:, 0].max(), r[:, 3].min(), r[:, 3].max(), (r[:, 1] > .02).sum(), (r[:, 1] > .1).sum(), (r[:, 1] > .5).sum(), r[:, 1].max(), r[:, 2].max()))
for w in sorted(worst, key=lambda w: -w[0])[:5]: print('  missed %.2f dB: really %.2f, said %.2f, fixed cases %.2f, nominal %.2f; %d tolerances, %.2f GHz %g deg %s' % w[:9], 'corner' if all(abs(abs(x) - 1) < .01 for x in w[9]) else w[9])
