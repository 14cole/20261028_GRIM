import sys, numpy as np, pickle
from gh import run
P49 = sys.argv[1]; out = sys.argv[2]
EX = open(P49 + '/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo').read()
def bridge(n): return EX.replace('3 16 0 ', '3 %d 0 ' % n).replace('1 32 10 ', '1 %d 10 ' % (2*n))
ANG = [7., 46., 84., 171., 217.]; res = {}
for strat, deg, ns in [('global', 1, (3, 8, 16, 32, 64, 128)), ('global', 2, (3, 8, 16, 32)), ('global', 3, (3, 8, 16)),
                       ('adaptive', 1, (16,)), ('local', 1, (16,))]:
    for n in ns:
        r = run(P49, bridge(n), 1., ANG, degree=deg, strategy=strat)
        if r.get('error'): print(strat, deg, n, r['error'][:300]); continue
        res[strat, deg, n] = (r['VV'][0], r['HH'][0], r['dense_largest_system'], r['condition_est_max'], r['residual_norm_max'], r['seconds'])
        print(strat, 'P%d' % deg, n, 'dofs', r['dense_largest_system'], 'cond %.2e res %.1e' % (r['condition_est_max'], r['residual_norm_max']), '%.1fs' % r['seconds'], r['quality_gate'] if not isinstance(r['quality_gate'], dict) else r['quality_gate'].get('status'), flush=True)
pickle.dump(res, open(out, 'wb'))
