"""Verify candidates level by level for two absorbers with nine and twelve tolerances: the reported margin is that of the last level."""
import sys, numpy as np
from ibc.compute import LayerConfig, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.robust_design import verify_candidates
from ibc.ui_options import INVERSE_SCORE_ROBUST
OFF = UncertaintyConfig(False, 0., 0., 0.); IN = 25.4
def t(b): return dict(bound=float(b), units='%', distribution='Uniform', group='', loading=0.)
def S(r, b): return LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=r, inv_rs_min=r, inv_rs_max=r, inv_rs_accuracy=1., tolerances=dict(sheet_resistance=t(b)))
def L(mm, e, bt, be): return LayerConfig(mm/IN, False, '', '', 0., material_source='constant', inv_t_min_in=mm/IN, inv_t_max_in=mm/IN, inv_t_accuracy_in=.01, constant_eps_real=e.real, constant_eps_imag=e.imag, constant_mu_real=1., constant_mu_imag=0., tolerances=dict(thickness=t(bt), eps_real=t(be)))
cases = {'9 tolerances': ([S(947.1, 10), L(11.926, 1.05+0j, 10, 5), S(478.2, 5), L(7.943, 1.05-.021j, 5, 10), S(256., 20), L(4.545, 3+0j, 2, 2)], [4.7589, 5.3537, 5.9486, 6.5435, 7.1383], 'tm'),
         '12 tolerances': ([S(628.2, 10), L(4.924, 1.05-.021j, 2, 2), S(276.9, 20), L(3.438, 2.2-.044j, 10, 5), S(166.4, 5), L(3.079, 3-.006j, 5, 2), S(512.1, 5), L(2.565, 3+0j, 2, 10)], [12.4091, 13.9602, 15.5113, 17.0625, 18.6136], 'te')}
for name, (cfgs, f, pol) in cases.items():
    limit = -13. if name[0] == '9' else -15.
    (c, _m, _f, _s), done = run_inverse_search(InverseSearchRequest(cfgs, f, [0., 5.], pol, OFF, INVERSE_SCORE_ROBUST, None, DesignGrid(cfgs), 1, 't', 0., 5., limit, None), stop_requested=lambda: False, progress=lambda *_: None)
    print('%s, limit %.0f dB. Inverse Design: worst %.2f dB (gap %+.2f)' % (name, limit, limit + c[0].score_db, c[0].score_db))
    for setup in (None, dict(samples=64, seed=1, repeats=4, levels=2), dict(samples=128, seed=12345, repeats=4, levels=2), dict(samples=64, seed=12345, repeats=4, levels=3)):
        v = verify_candidates(cfgs, c, f, [0., 5.], pol, OFF, limit, setup, continuous=False)['candidates'][0]
        print('   Verify %-62s worst by level' % (setup or 'as set at the start'), [round(h['worst_reflection_db'], 2) for h in v['refinement_history']], '-> margin %+.2f dB, stable %s' % (v['worst_margin_db'], v['sampled_stable']))
