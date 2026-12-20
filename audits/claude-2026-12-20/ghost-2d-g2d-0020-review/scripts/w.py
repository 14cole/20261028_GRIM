"""Reviewer's worker (G2D-0020): one fresh-process monostatic solve of a reviewer case on a chosen exported tools/GHOST tree.
usage: w.py TREE CASES_DIR CASE MODE THREADS OUT.json      MODE: automatic | dense | compressed
Writes timings, stage seconds, backend, gate, condition estimate, peak RSS and the 361 x 2 complex fields (OUT.npy)."""
import sys, os, time, json, hashlib, resource
from types import SimpleNamespace
tree, casedir, case, mode, threads, out = sys.argv[1:]; threads = int(threads)
for k in list(os.environ):
    if k.startswith('GHOST_') and k != 'GHOST_HMATRIX_COMPACT_SAMPLING': os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = str(threads)
import numpy as np
sys.path.insert(0, tree); sys.path.insert(1, casedir)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver
from ghost_backend.linalg.refined_lu import linear_precision
assert os.path.realpath(solver.__file__).startswith(os.path.realpath(tree))
import cases
b = SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot, parse_geometry=parse_geometry, ROOT=tree)
s, d, f, u = cases.shape(b, case)
opts = dict(assembly_threads=threads, blas_threads=threads, basis_order=1, mesh_strategy='global', factorization=mode, angle_batch_size=256, rhs_compression='auto', dense_residual_storage='auto')
t = time.perf_counter(); c = time.process_time()
with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision('double'):
    res = solver.solve_monostatic_rcs_2d(s, [f], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=False, compute_condition_number=True)
el = time.perf_counter() - t; cpu = time.process_time() - c; m = res['metadata']
x = np.full((361, 2), np.nan, complex)
for v in res['samples']: x[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
assert len(res['samples']) == 722 and np.isfinite(x).all()
np.save(out[:-5] + '.npy', x)
json.dump(dict(case=case, mode=mode, threads=threads, seconds=el, cpu=cpu, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, n=m['dense_largest_system'], backend=m['linear_backend'],
               cond=m['condition_est_max'], gate=bool(m['quality_gate']['passed']), stages=m['runtime_profile']['stage_seconds'], digest=hashlib.sha256(x.tobytes()).hexdigest(),
               input=hashlib.sha256(json.dumps({k: v for k, v in s.items() if k != 'source_path'}, sort_keys=True, default=str).encode()).hexdigest()), open(out, 'w'))
print(os.path.basename(out), m['linear_backend'], m['dense_largest_system'], round(el, 2), flush=True)
