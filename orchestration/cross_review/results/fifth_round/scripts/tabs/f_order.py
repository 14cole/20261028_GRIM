"""Inverse Design with nine or more tolerances and several designs: is the list in the order of the gaps it shows? argv seed seconds"""
import sys, time, numpy as np
from ibc.compute import LayerConfig, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.ui_options import INVERSE_SCORE_ROBUST
rng = np.random.default_rng(int(sys.argv[1])); end = time.time() + float(sys.argv[2]); OFF = UncertaintyConfig(False, 0., 0., 0.); IN = 25.4; n = bad = 0; worst = (0,)
def t(b): return dict(bound=float(b), units='%', distribution='Uniform', group='', loading=0.)
while time.time() < end:
    cfgs = []; f0 = float(rng.uniform(5, 14)); f = [round(f0*x, 4) for x in (.8, .9, 1., 1.1, 1.2)]
    for i in range(3):
        r = float(np.exp(rng.uniform(np.log(150), np.log(2000)))); cfgs.append(LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=r, inv_rs_min=r, inv_rs_max=r*1.3, inv_rs_accuracy=r*.15, tolerances=dict(sheet_resistance=t(rng.choice([5, 10, 20])))))
        e = float(rng.choice([1.05, 2.2, 3.])); d = 299.8/f0/4/np.sqrt(e)/IN; cfgs.append(LayerConfig(d, False, '', '', 0., material_source='constant', inv_t_min_in=d*.9, inv_t_max_in=d*1.1, inv_t_accuracy_in=d*.1, constant_eps_real=e, constant_eps_imag=-.02*e, constant_mu_real=1., constant_mu_imag=0., tolerances=dict(thickness=t(rng.choice([2, 5, 10])), eps_real=t(rng.choice([2, 5, 10])))))
    (c, _m, _f, _s), done = run_inverse_search(InverseSearchRequest(cfgs, f, [0.], 'te', OFF, INVERSE_SCORE_ROBUST, None, DesignGrid(cfgs), 10, 't', 0., 0., -10., None), stop_requested=lambda: False, progress=lambda *_: None)
    g = np.array([x.score_db for x in c]); n += 1; drop = float(np.max(np.maximum.accumulate(g) - g))
    if drop > .005: bad += 1
    if drop > worst[0]: worst = (drop, np.round(g, 3).tolist(), done.get('total'))
print('searches', n, 'lists out of order', bad, 'worst', worst)
