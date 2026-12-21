"""One fresh-process solve of an unseen shape. usage: one.py TREE MYSRC CASE MODE(time|direct) OUT.npy"""
import sys, json, time, resource, hashlib
t_proc = time.perf_counter()
tree, mysrc, case, mode, out = sys.argv[1:]
sys.path.insert(0, tree); sys.path.insert(0, mysrc)
import numpy as np, unseen
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.twod.assembly.native import near
calls = {}
if mode != 'time':
    for a in ('p1_fixed', 'p1_touching'):
        if hasattr(near, a):
            f = getattr(near, a)
            def w(*x, _f=f, _a=a, **k):
                r = _f(*x, **k)
                if r is not None: calls[_a] = calls.get(_a, 0)+1
                return r
            setattr(near, a, w)
scene = build_geometry_snapshot(*parse_geometry(unseen.text(case)))
opt = dict(automatic_options(5.), assembly_threads=1, blas_threads=1, basis_order=1, mesh_strategy='global', angle_batch_size=256)
if mode == 'direct': opt.update(factorization='dense', rhs_compression='off', dense_residual_storage='memory')
t = time.perf_counter()
with execution_scope(opt, limit_blas=True), compact_samples():
    r = solve_monostatic_rcs_2d(scene, [unseen.FREQ[case]], list(range(361)), geometry_units='meters', strict_quality_gate=True, compute_condition_number=True)
wall = time.perf_counter()-t; m = r['metadata']
F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(361, 2)
if out != '-': np.save(out, F)
print(json.dumps(dict(case=case, mode=mode, wall=wall, process=time.perf_counter()-t_proc, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, stages=m['runtime_profile']['stage_seconds'],
                      backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], passed=bool(m['quality_gate']['passed']), digest=hashlib.sha256(F.tobytes()).hexdigest(), calls=calls)))
