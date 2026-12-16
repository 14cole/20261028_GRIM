"""Recovery under the Automatic policy with an injected late correction failure (in memory only).
usage: rec.py GHOST_ROOT GEO FREQS UNITS OUT.json budget=GiB|plan [fail=K] [tilefail=1] [densefail=1] [angles=a,b,..] [batch=2] [rhs=off] [env=..]
fail=K      the K-th call of HMatrixFactor._checked_refine raises CorrectionRejected (K=2: after one accepted batch)
tilefail=1  every tiled (CompressedFactor, non-hierarchical) solve then raises its own rejection, so the replay fails too
densefail=1 the dense LU attempt raises MemoryError when it factors
"""
import json, os, sys, time, resource, warnings, traceback
import numpy as np
root, geo, freqs, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('GHOST_HMATRIX_EXPERIMENT', 'GHOST_HMATRIX_MIN_UNKNOWNS'): os.environ.pop(k, None)
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
sys.path.insert(0, root)
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.selection import select_backend
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.compressed.factor import CompressedFactor
from ghost_backend.linalg.dense import DenseFactor
snapshot, directory = load_geometry_snapshot(geo, {})
F = [float(x) for x in freqs.split(',')]; ang = [float(x) for x in kw.get('angles', '10,15,20,25').split(',')]
def opts(budget): return dict(automatic_options(budget), assembly_threads=1, blas_threads=1, mesh_strategy='global', angle_batch_size=int(kw.get('batch', 2)), rhs_compression=kw.get('rhs', 'off'))
args = dict(geometry_snapshot=snapshot, frequencies_ghz=F, elevations_deg=ang, material_base_dir=directory, geometry_units=units)
rep = dict(geo=os.path.basename(geo), freqs=F, angles=ang, options=kw)
if kw['budget'] == 'plan':
    plan = []
    for v in [float(x) for x in kw.get('plans', '4,2,1.5,1.2,1,.9,.8,.78,.75,.7,.65,.6,.55,.5,.45,.4,.3').split(',')]:
        try:
            with execution_scope(opts(v)):
                fc = select_backend(args, opts(v)); plan.append(dict(budget=v, selected=fc['selected'], retry=fc['retry_order'], peaks={a: b.get('peak_gb') for a, b in fc['candidates'].items()}))
        except MemoryError as exc: plan.append(dict(budget=v, refused=str(exc)[:120]))
        print(plan[-1], flush=True)
    rep['plan'] = plan; json.dump(rep, open(out, 'w'), indent=1); sys.exit()
budget = float(kw['budget']); calls = []; tile_calls = []; dense_calls = []; classes = []
Rejected = getattr(hm, 'CorrectionRejected', hm.HMatrixRejected)
old = HMatrixFactor._checked_refine if hasattr(HMatrixFactor, '_checked_refine') else None
def fake(self, *a, **k):
    calls.append(self.label)
    if len(calls) == int(kw.get('fail', 0)): raise Rejected('injected after %d accepted batch(es)' % (len(calls)-1))
    return old(self, *a, **k)
if old is not None: HMatrixFactor._checked_refine = fake
old_solve = CompressedFactor.solve
def tile_solve(self, rhs):
    if type(self) is CompressedFactor:
        tile_calls.append(self.label)
        if kw.get('tilefail') == '1': raise type(self)._correction_rejection('injected tiled failure')
    return old_solve(self, rhs)
CompressedFactor.solve = tile_solve
old_dense = DenseFactor._factor_double
def dense_factor(self, *a, **k):
    dense_calls.append(len(self.a))
    if kw.get('densefail') == '1': raise MemoryError('injected dense allocation failure')
    return old_dense(self, *a, **k)
DenseFactor._factor_double = dense_factor
def field(x): return np.array([complex(v['rcs_amp_real'], v['rcs_amp_imag']) for v in x['samples']])
t0 = time.perf_counter()
try:
    with warnings.catch_warnings(record=True) as w_:
        warnings.simplefilter('always')
        with execution_scope(opts(budget), limit_blas=True):
            result = solve_monostatic_rcs_2d(snapshot, F, ang, material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
    md = result['metadata']; sel = md.get('backend_selection') or {}
    samples = result['samples']; keys = [(s.get('frequency_ghz'), s.get('theta_inc_deg'), s.get('polarization')) for s in samples]
    rep.update(error=None, backend=md.get('linear_backend'), selected=sel.get('selected'), initial=sel.get('initial_selection'), failed_attempts=sel.get('failed_attempts'), correction_tile_retry=sel.get('correction_tile_retry'), sheet_tile_retry=sel.get('sheet_tile_retry'),
               retry_order=sel.get('retry_order'), samples=len(samples), distinct_keys=len(set(keys)), expected=len(F)*len(ang)*2, gate=md['quality_gate']['passed'], warnings=sorted({str(x.message)[:200] for x in w_}),
               factors=[{k: v for k, v in f.items() if not isinstance(v, (dict, list))} for f in (md.get('compressed_factors') or [])], dofs=md.get('dense_largest_system'))
    got = field(result)
except BaseException as exc:
    cause = exc.__cause__; rep.update(error='%s: %s' % (type(exc).__name__, str(exc)[:400]), cause=None if cause is None else '%s: %s' % (type(cause).__name__, str(cause)[:300]), context=None if exc.__context__ is None else type(exc.__context__).__name__, trace=traceback.format_exc()[-1200:]); got = None
rep.update(seconds=time.perf_counter()-t0, hierarchical_refine_calls=len(calls), tiled_solves=len(tile_calls), dense_factorizations=dense_calls, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, budget_gib=budget)
if got is not None:
    HMatrixFactor._checked_refine = old if old is not None else None; CompressedFactor.solve = old_solve; DenseFactor._factor_double = old_dense
    with execution_scope(dict(opts(None), factorization='dense'), limit_blas=True):
        ref = solve_monostatic_rcs_2d(snapshot, F, ang, material_base_dir=directory, geometry_units=units, compute_condition_number=True, strict_quality_gate=False)
    r = field(ref).reshape(-1, 2); g = got.reshape(-1, 2); rep['field_vs_dense'] = float(np.max(abs(r-g)/np.max(abs(r), axis=0)))
json.dump(rep, open(out, 'w'), indent=1, default=str); print(json.dumps({k: v for k, v in rep.items() if k not in ('factors', 'trace')}, default=str))
