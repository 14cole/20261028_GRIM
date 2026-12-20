"""Reviewer's matrix capture (G2D-0021): one dense direct solve of a reviewer case on a chosen tools/GHOST tree; saves every system matrix,
the 361 x 2 fields and counts of native P1 calls that returned a result.
usage: mat.py TREE CASES_DIR CASE MODE OUT_PREFIX [FACTORIZATION]     MODE: plain | disabled   (disabled sets near.ENABLED = False)"""
import sys, os, json, hashlib
from types import SimpleNamespace
tree, casedir, case, mode, out = sys.argv[1:6]; fact = sys.argv[6] if len(sys.argv) > 6 else 'dense'
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
sys.path.insert(0, tree); sys.path.insert(1, casedir)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver
from ghost_backend.twod.assembly.native import near
from ghost_backend.linalg import sweep
from ghost_backend.linalg.refined_lu import linear_precision
assert os.path.realpath(solver.__file__).startswith(os.path.realpath(tree))
count = dict(touching=0, fixed=0, touching_none=0, fixed_none=0)
if mode == 'disabled': near.ENABLED = False
for name in ('p1_touching', 'p1_fixed'):
    if hasattr(near, name):
        def wrap(f, key):
            def g(*a, **k):
                r = f(*a, **k); count[key if r is not None else key + '_none'] += 1; return r
            return g
        setattr(near, name, wrap(getattr(near, name), name[3:]))
import cases
b = SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot, parse_geometry=parse_geometry, ROOT=tree)
s, d, f, u = cases.shape(b, case)
if os.environ.get('CASE_GHZ'): f = float(os.environ['CASE_GHZ'])
mats = []; orig = sweep.solve; last = [None]
def hook(fac, rhs, *a, **k):
    if last[0] is not fac and fact == 'dense': last[0] = fac; mats.append(np.array(fac.a, copy=True))
    return orig(fac, rhs, *a, **k)
sweep.solve = hook
opts = dict(assembly_threads=1, blas_threads=1, basis_order=int(os.environ.get('CASE_ORDER', '1')), mesh_strategy='global', factorization=fact, angle_batch_size=256, rhs_compression='off', dense_residual_storage='auto')
with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision('double'):
    res = solver.solve_monostatic_rcs_2d(s, [f], list(range(361)), geometry_units=os.environ.get('CASE_UNITS', u), material_base_dir=d, strict_quality_gate=False, compute_condition_number=True)
x = np.full((361, 2), np.nan, complex)
for v in res['samples']: x[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
m = res['metadata']; np.save(out + '.fields.npy', x)
for i, a in enumerate(mats): np.save(out + '.A%d.npy' % i, a)
json.dump(dict(case=case, mode=mode, n=m['dense_largest_system'], backend=m['linear_backend'], cond=m['condition_est_max'], gate=bool(m['quality_gate']['passed']), native=count, has_p1=hasattr(near, 'p1_touching'),
               p1_loaded=bool(near._p1_functions()) if hasattr(near, '_p1_functions') else None, matrices=[hashlib.sha256(a.tobytes()).hexdigest() for a in mats], fields=hashlib.sha256(x.tobytes()).hexdigest(),
               seconds=m['runtime_profile']['stage_seconds']), open(out + '.json', 'w'))
print(os.path.basename(out), m['dense_largest_system'], m['linear_backend'], count, flush=True)
