"""Reviewer's probe for G2D-0027 (own driver).  usage: probe.py TREE CASES_DIR OUT.jsonl TAG CASE MODE CAUSE TRIGGER [FREQS]
MODE: mono | bi | bidesk | monodesk | monock    CAUSE: none rebuild twice guard skip late2 mem cb abort    TRIGGER: batch number (1-based) in HH of the faulted frequency."""
import sys, os, json, time, hashlib, tempfile
from types import SimpleNamespace
from unittest.mock import patch
tree, casedir, out, tag, case, mode, cause, trigger = sys.argv[1:9]; trigger = int(trigger)
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'; os.environ['GHOST_HMATRIX_EXPERIMENT'] = 'weighted'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
sys.path.insert(0, tree); sys.path.insert(1, casedir)
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import fields, checkpoints as ck
from ghost_backend.twod.solver import solve_monostatic_rcs_2d as mono, solve_bistatic_rcs_2d as bi
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg import sweep
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.compressed import hmatrix as hm
import cases
b = SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot, parse_geometry=parse_geometry, ROOT=tree)
snap, d, f0, u = cases.shape(b, case)
freqs = [float(v) for v in sys.argv[9].split(',')] if len(sys.argv) > 9 else [f0]; where = int(os.environ.get('WHERE', len(freqs) > 1)); NANG = int(os.environ.get('NANG', 40)); WIDTH = int(os.environ.get('WIDTH', 13))
bist = mode.startswith('bi'); ang = [float(v) for v in range(NANG)]; OBS = [33., 147., 301.]
data = dict(geometry_snapshot=snap, frequencies_ghz=freqs, geometry_units=u, strict_quality_gate=True, compute_condition_number=True)
data.update(dict(incidence_angles_deg=ang, observation_angles_deg=OBS) if bist else dict(elevations_deg=ang))
opts = dict(automatic_options(6.), assembly_threads=1, blas_threads=1, basis_order=1, angle_batch_size=WIDTH, rhs_compression='auto', factorization='compressed', mesh_strategy='global', dense_residual_storage='auto')
T = dict(tag=tag, tree=os.path.basename(tree), case=case, mode=mode, cause=cause, trigger=trigger, freqs=freqs, calls=[], inj=[], delivered=0, delivered_by_channel={}, error=None)
fbase = fields._solve_fields; solve0 = sweep.solve; se0 = HMatrixFactor.sampled_errors; st = dict(ch=-1, k=0, cur=0, events=[])
def hit(): return st['cur'] == where and st['ch'] % 2 == 1          # HH of the faulted frequency
def field(*a, **kw):
    st['ch'] += 1; st['k'] = 0; rec = kw.get('receive_cut')
    if rec:
        ch = st['ch']
        def watch(i, amp, res):
            if cause == 'cb' and hit() and i == 20: T['inj'].append(['callback', i]); raise RuntimeError('consumer failed')
            rec(i, amp, res); T['delivered'] += 1; T['delivered_by_channel'][str(ch)] = T['delivered_by_channel'].get(str(ch), 0) + 1
        kw['receive_cut'] = watch
    return fbase(*a, **kw)
def sampled(f, x, bb):
    v = se0(f, x, bb)
    if hit() and cause in ('rebuild', 'twice', 'guard', 'late2', 'abort') and not T['inj'] and st['k'] == trigger:
        T['inj'].append(['refusal', st['k'], int(f.a.assembly_generation)]); return np.full_like(v, 2e-12)
    if hit() and cause == 'twice' and len(T['inj']) == 1 and f.a.assembly_generation:
        T['inj'].append(['refusal2', st['k'], int(f.a.assembly_generation)]); return np.full_like(v, 2e-12)
    return v
def batch(f, bb, *a, **kw):
    st['k'] += 1
    if st['k'] == 1: st['events'].append(f.event)
    g0 = int(f.a.assembly_generation)
    if hit() and cause == 'abort' and st['k'] == trigger + 1: T['inj'].append(['interrupt', st['k']]); raise InterruptedError('interrupted')
    if hit() and cause == 'mem' and st['k'] == trigger: T['inj'].append(['memory', st['k']]); raise MemoryError('injected')
    x = solve0(f, bb, *a, **kw)
    if hit():
        if cause == 'guard' and st['k'] == trigger + 1: f.a.assembly_generation += 1; T['inj'].append(['synthetic+1', st['k']])     # second (synthetic) change right after a real one
        if cause == 'late2' and len(T['inj']) == 1 and st['k'] == trigger + 3: f.a.assembly_generation += 1; T['inj'].append(['synthetic+1 late', st['k']])
        if cause == 'skip' and st['k'] == trigger: f.a.assembly_generation += 2; T['inj'].append(['synthetic+2', st['k']])
    T['calls'].append([st['ch'], st['k'], int(bb.shape[1]), g0, int(f.a.assembly_generation)]); return x
real = bi if bist else mono
def wrapper(**kw):
    st['cur'] = freqs.index(kw['frequencies_ghz'][0]); T.setdefault('seen', []).append(st['cur']); return real(**kw)
def digest(rows, fr):
    ks = [(r['frequency_ghz'], r['theta_inc_deg'], r['theta_scat_deg'], r['polarization']) for r in rows]
    assert len(ks) == len(set(ks)) == len(fr)*NANG*2*(3 if bist else 1), len(ks); assert {k[0] for k in ks} == set(fr)
    amp = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows]); assert np.isfinite(amp).all()
    return dict(count=len(ks), fields=hashlib.sha256(amp.tobytes()).hexdigest()[:16], order=hashlib.sha256(json.dumps(ks).encode()).hexdigest()[:16])
folder = os.environ.get('STORE') or tempfile.mkdtemp(prefix='probe-', dir=os.path.dirname(out)); desk = RecoveryRun.create(folder, data, opts, 'double', False) if mode.endswith('desk') else None; t0 = time.perf_counter()
with execution_scope(opts, limit_blas=True), compact_samples(), patch.object(fields, '_solve_fields', field), patch.object(sweep, 'solve', batch), patch.object(HMatrixFactor, 'sampled_errors', sampled), patch.object(hm, 'secrets', SimpleNamespace(randbits=lambda n: int(os.environ.get('DRAW', 555)))):
    try:
        if mode == 'monock': res = ck.run_checkpointed(wrapper, data, folder, opts, 'double', False, frequency_workers=1)
        elif desk is not None: res = run_fresh(wrapper, data, opts, 'double', False, frequency_workers=1, recovery=desk)
        else: res = wrapper(**data)
        T.update(digest(res['samples'], freqs)); T.update(gate=res['metadata'].get('quality_gate', {}).get('passed'), backend=res['metadata'].get('linear_backend'))
    except BaseException as e:
        chain = []; c = e
        while c is not None and len(chain) < 4: chain.append(type(c).__name__); c = c.__cause__
        T.update(error=str(e)[:160], error_class=type(e).__name__, cause_chain=chain, mro=[k.__name__ for k in type(e).__mro__][:5], discard='Discard this cut' in str(e), attrs=sorted(k for k in vars(e))[:8])
T.update(wall=time.perf_counter() - t0, events=[{k: v for k, v in e.items() if 'generation' in k or 'tightened' in k} for e in st['events']], store=os.path.basename(folder))
if desk is not None:
    rr = RecoveryRun.open(desk.directory); rr.verify_inputs(); T['saved'] = rr.completed(); T['saved_digests'] = [digest(rr.load(f)['samples'], [f]) for f in rr.completed()]
    T['exported'] = len(list((rr.directory/'completed').glob('*.grim'))); T['all_files'] = sum(len(fs) for _, _, fs in os.walk(str(rr.directory)))
    T['saved_generation'] = [[{k: v for k, v in e.items() if 'generation' in k} for e in rr.load(f)['metadata'].get('compressed_factors', [])] for f in rr.completed()]
if mode == 'monock':
    cp = ck.FrequencyCheckpoints(folder, ck.input_identity(data, opts, 'double', False), False); T['saved'] = [v for v in freqs if cp.available(v)]; T['saved_digests'] = [digest(cp.load(v)['samples'], [v]) for v in T['saved']]
    T['saved_generation'] = [[{k: v for k, v in e.items() if 'generation' in k} for e in cp.load(v)['metadata'].get('compressed_factors', [])] for v in T['saved']]
open(out, 'a').write(json.dumps(T, default=str) + '\n')
print(tag, T['tree'], mode, cause, trigger, '%.1fs' % T['wall'], 'ERR ' + T['error_class'] + ': ' + T['error'][:90] if T['error'] else 'ok ' + T.get('fields', ''), 'discard', T.get('discard'), 'delivered', T['delivered'], 'saved', T.get('saved'), 'inj', T['inj'], 'events', T['events'][-2:], flush=True)
