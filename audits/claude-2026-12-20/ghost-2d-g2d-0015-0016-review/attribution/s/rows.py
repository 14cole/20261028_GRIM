"""Reviewer's check of the row-block meaning on unmodified main: which block of the outer interface carries the incident field (trace equation)
and which its normal derivative (flux equation), and that the inner-interface rows have zero right-hand side.  usage: rows.py BASE_TREE CASES_DIR"""
import os, sys
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
sys.path.insert(0, os.path.join(sys.argv[1], 'tools', 'GHOST', 'scripts')); sys.path.insert(1, sys.argv[2])
import benchmark_twod_asymmetric as b, shell
from ghost_backend.execution.options import validate_options
os.environ.update(OFFSET_TEST='1', SLIM='0'); N = 320; s, d, f, u = shell.geometry(b, 400, N)
cfg = validate_options(dict(assembly_threads=1, blas_threads=1, basis_order=1, mesh_strategy='global', factorization='dense', angle_batch_size=256, rhs_compression='off'))
got = []; orig = b.sweep.solve
def solve(fac, rhs, *a, **k): got.append(np.array(rhs)); return orig(fac, rhs, *a, **k)
b.sweep.solve = solve
with b.execution_scope(cfg, limit_blas=True), b.compact_samples():
    b.solve_monostatic_rcs_2d(s, [f], [0, 90], geometry_units=u, material_base_dir=d, strict_quality_gate=False)
k = 2*np.pi*1e9/299792458.; alpha = -2*np.pi*np.arange(N)/N
for pol, rhs in zip(('first system', 'second system'), got):
    print(pol, 'shape', rhs.shape, 'inner rows max |rhs|', float(np.abs(rhs[2*N:]).max()))
    for name, blk in (('rows 0..N (0,minus)', rhs[:N]), ('rows N..2N (0,plus)', rhs[N:2*N])):
        for c, phi in enumerate((0., np.pi/2)):
            m = np.abs(blk[:, c]); cosn = np.abs(np.cos(alpha - phi))
            print('   %s angle %3.0f: min/max |rhs| %.3e  correlation with |cos(node - incidence)| %.4f' % (name, np.degrees(phi), m.min()/m.max(), np.corrcoef(m, cosn)[0, 1]))
