import sys, numpy as np
from gh import run
root = sys.argv[1]; n = int(sys.argv[2]); backend = sys.argv[3]
ex = (root + '/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo')
text = open(ex, encoding='utf-8').read().replace('3 16 0 ', '3 %d 0 ' % n).replace('1 32 10 ', '1 %d 10 ' % (2*n))
r = run(root, text, 1., [7., 46., 84., 171., 217.], backend=backend, extra=dict(dump_meta=True))
print(n, backend, 'error:', r.get('error'), '| dofs', r.get('dense_largest_system'), r.get('linear_backend'), '%.1fs' % r['seconds'], 'cond', r.get('condition_est_max'), 'warnings', r.get('warnings'))
print(r['stderr'][-1500:])
if 'VV' in r: np.savez(sys.argv[4], VV=r['VV'], HH=r['HH'])
