"""Root cause of the TE stagnation: vary the sharp-vertex grading floor in memory only (no file changed).
usage: t_floor.py ROOT REF.pkl"""
import sys, pickle, numpy as np
root = sys.argv[1]; sys.path.insert(0, root); ref = pickle.load(open(sys.argv[2], 'rb'))
from scene import ghost_text
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver, geometry as geo
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
cases = {'A': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)]), 'E': dict(bodies=[mat(B0, 12+0j, 1+0j), mat(B1, 9+0j, 2+0j)], sheets=[(-.045, .055, 377+0j)]),
         'Y': dict(bodies=[mat(B0, 40+0j, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)])}
ANG = [7., 46., 84., 171., 217.]
opts = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=2, blas_threads=2)
for name, c in cases.items():
    keep = {}
    for floor in (1e-5, 1e-6, 1e-7, 1e-8):
        geo.SHARP_GRADING_MIN_PANEL_M = floor
        try:
            with execution_scope(opts, limit_blas=True):
                r = solver.solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(ghost_text(n=32, ys=0., **c))), [1.], ANG, geometry_units='meters', compute_condition_number=True)
            a = {p: np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['co_solved_samples'][p]]) for p in ('VV', 'HH')}; m = r['metadata']
            keep[floor] = a['VV']
            print('%s floor %.0e m: dofs %-5s cond %.1e res %.1e | TE/VV error %.2e  TM/HH error %.2e' % (name, floor, m.get('dense_largest_system'), m.get('condition_est_max'), m.get('residual_norm_max'),
                  np.max(abs(a['VV']-ref[name, True, 'inf']))/np.max(abs(ref[name, True, 'inf'])), np.max(abs(a['HH']-ref[name, False, 'inf']))/np.max(abs(ref[name, False, 'inf']))), flush=True)
        except Exception as e: print(name, floor, type(e).__name__, str(e)[:200])
    def aitken(x, y, z): return z - (z-y)**2/((z-y)-(y-x))
    rt = ref[name, True, 'inf']
    for trip in ((1e-5, 1e-6, 1e-7), (1e-6, 1e-7, 1e-8)):
        if all(t in keep for t in trip):
            e = aitken(*[keep[t] for t in trip]); print('%s  Aitken extrapolation over floors %s: TE/VV error %.2e' % (name, trip, np.max(abs(e-rt))/np.max(abs(rt))), flush=True)
