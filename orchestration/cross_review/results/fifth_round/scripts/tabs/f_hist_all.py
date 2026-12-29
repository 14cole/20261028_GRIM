"""Absorbers that are good as drawn (sheets on spacers), tolerances for each layer, FREDDY's default 64 samples: worst reflection of the whole band as Verify and Inverse Design judge it, against my own search. argv: seed seconds pmin pmax"""
import sys, time, numpy as np, ibc.robust_design as R
R.peaks = lambda grid: np.arange(grid.size)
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
    return c[0].score_db, v['worst_margin_db'], [h['worst_reflection_db'] for h in v['refinement_history']]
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
    limit = -10.
    g, m, h = pages(stack, params, f, ang, pol, limit); rows.append((p, max(h) - h[-1], limit + g - h[-1], h[-1], g))
r = np.array(rows); print('designs %d, %d to %d tolerances: an earlier level of Verify had found more than the last one by > 0.05 dB in %d, > 0.1 in %d, largest %.2f dB; Inverse Design higher than Verify by > 0.05 in %d, largest %.2f, Verify higher than Inverse Design by > 0.05 in %d, largest %.2f' % (len(r), r[:, 0].min(), r[:, 0].max(), (r[:, 1] > .05).sum(), (r[:, 1] > .1).sum(), r[:, 1].max(), (r[:, 2] > .05).sum(), r[:, 2].max(), (r[:, 2] < -.05).sum(), -r[:, 2].min()))
