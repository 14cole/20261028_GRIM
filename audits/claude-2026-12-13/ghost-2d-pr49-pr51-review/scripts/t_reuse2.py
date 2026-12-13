"""Entrywise check of the reused TM matrix (PR 51) against a freshly assembled TM matrix. usage: t_reuse2.py P51 GEO FREQ"""
import sys, numpy as np
sys.path.insert(0, sys.argv[1])
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import sheet_dielectric as sd
snap, folder = load_geometry_snapshot(sys.argv[2], {}); f = float(sys.argv[3]); ANG = [0., 30., 60., 90., 120., 150., 180., 210., 240., 270., 300., 330.]
cap = {}; orig = sd._dense_matrix
def grab(tag):
    def inner(oracle):
        m = orig(oracle); cap[tag, oracle.pol] = m.copy(); return m
    return inner
opts = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1)
def amps(s): return np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s])
with execution_scope(opts, limit_blas=True):
    sd._dense_matrix = grab('pair')
    pair = solver.solve_monostatic_rcs_2d(snap, [f], ANG, geometry_units='meters', material_base_dir=folder, compute_condition_number=True)
    sd._dense_matrix = grab('alone')
    tm = solver.solve_monostatic_rcs_2d_single_polarization(snap, [f], ANG, 'TM', geometry_units='meters', material_base_dir=folder, compute_condition_number=True)
A, B = cap['pair', 'TM'], cap['alone', 'TM']; D = abs(A - B)
print('unknowns', len(A), 'reuses', pair['metadata']['assembled_system_reuses'])
print('reused TM matrix vs fresh TM matrix: max |diff| %.2e (matrix max %.2e), max entrywise relative diff where |fresh| > 1e-12*max: %.2e' % (D.max(), abs(B).max(), (D/np.maximum(abs(B), 1e-300))[abs(B) > 1e-12*abs(B).max()].max()))
i, j = np.unravel_index(np.argmax(D), D.shape); print('  largest difference at row %d col %d: reused %s fresh %s' % (i, j, A[i, j], B[i, j]))
rowmax = abs(B).max(axis=1); print('  row scale range of the system: %.2e .. %.2e ; diff relative to row max: %.2e' % (rowmax.min(), rowmax.max(), (D.max(axis=1)/rowmax).max()))
a, b = amps(pair['co_solved_samples']['HH']), amps(tm['samples'])
cm = pair['metadata']['channel_metadata']
print('HH pair vs standalone TM: %.2e ; residuals: pair VV %.1e, pair HH %.1e, standalone TM %.1e' % (np.max(abs(a-b))/np.max(abs(b)), cm['VV']['residual_norm_max'], cm['HH']['residual_norm_max'], tm['metadata']['residual_norm_max']))
x = np.linalg.solve(B, np.ones(len(B))); print('  fresh matrix, plain LAPACK solve residual %.1e ; reused matrix %.1e' % (np.linalg.norm(B@x-1)/np.sqrt(len(B)), np.linalg.norm(A@np.linalg.solve(A, np.ones(len(A)))-1)/np.sqrt(len(A))))
