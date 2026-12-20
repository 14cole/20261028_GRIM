"""One fresh desktop-style frequency sweep (run_fresh) in this process, or only its plan (review of draft #79).
usage: fsw.py TREE TAG OUTDIR key=value ...
keys  geo=trap2|rotated80|airfoil|blob3|<fixture of scripts.benchmark_twod_asymmetric>|file:<path.geo>   fs=a,b,c   budget=<GiB>   mesh=global|adaptive
      size=<segment sizing>   angles=<N, 0..N-1 degrees; default 361>   method=auto|ref (ref: fixed dense LU, one thread, direct right-hand sides, 6 GiB)
      workers=auto|<N>   phys=<N> make the planner believe N physical cores (parent process only)   plan=1 stop at the dispatch decision
      prof=<factorization override>   threads=<assembly and BLAS threads override>   disp=1 frequency-dependent materials (rotated80 only)
      fail=<f>:<pol>:<modes|*>:<Exception>  injected channel failure in the parent process (sequential dispatch only)
Nothing in the product is modified on disk; wrappers below only record."""
import os, sys, json, time, hashlib
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
tree, tag, outdir, *rest = sys.argv[1:]
op = dict(a.split('=', 1) for a in rest)
if op.get('blasenv'):
    for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = op['blasenv']
root = os.path.join(tree, 'tools', 'GHOST'); sys.path.insert(0, root)
import numpy as np
from ghost_backend.execution import options as O, frequency_sweep as FS, fresh_sweep
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver
if 'phys' in op:
    O.physical_core_count(); O._PHYSICAL_CORES[:] = [int(op['phys'])]
name = op.get('geo', 'rotated80')
if name == 'airfoil':
    snap, base = load_geometry_snapshot(os.path.join(root, 'ghost_backend', 'airfoil.geo'), {}); units = 'inches'
elif name.startswith('file:'):
    snap, base = load_geometry_snapshot(name[5:], {}); units = op.get('units', 'meters')
else:
    from scripts.benchmark_twod_asymmetric import geometry
    snap, base, _, units = geometry(name)
if 'size' in op:
    for seg in snap['segments']: seg['properties'][1] = op['size']
if op.get('disp') == '1':
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mat'); snap['dielectrics'] = [['1', 'disp1.csv'], ['2', 'disp2.csv']]
fs = [float(v) for v in op['fs'].split(',')]; angles = list(range(int(op.get('angles', 361))))
request = dict(geometry_snapshot=snap, material_base_dir=base, geometry_units=units, frequencies_ghz=fs, elevations_deg=angles,
               compute_condition_number=True, strict_quality_gate=op.get('strict', '1') == '1')
ref = op.get('method', 'auto') == 'ref'
opts = dict(O.automatic_options(6. if ref else float(op['budget'])), mesh_strategy=op.get('mesh', 'global'))
if ref: opts.update(factorization='dense', rhs_compression='off', assembly_threads=1, blas_threads=1)
if 'prof' in op: opts.update(factorization=op['prof'])
if 'threads' in op: opts.update(assembly_threads=int(op['threads']), blas_threads=int(op['threads']))
rec = dict(tree=os.path.basename(tree.rstrip('/')), tag=tag, options=op, frequencies=fs, trials=[], decision=[], units={}, done=[], visits=[])

class Planned(Exception): pass
plan0 = FS._plan
def plan(arguments, options_, certified, frequencies, workers, budget, cores, **kw):
    out = plan0(arguments, options_, certified, frequencies, workers, budget, cores, **kw)
    rec['trials'].append(dict(workers=workers, available=budget, cores=cores, records=[dict(f=r['frequency'], sel=(r['selection'] or {}).get('selected'), mem=r['memory_gib'], cost=r['cost'], cpus=r['cpus'], disk=r['temporary_disk_bytes'],
                         batch=r['angle_batch_size'], paired=r.get('paired_memory_gib'), retry=(r['selection'] or {}).get('retry_order')) for r in out]))
    return out
FS._plan = plan
if hasattr(FS, '_prefer_serial_dense'):
    pref0 = FS._prefer_serial_dense
    def pref(records, available, cores, arguments, options_, budget):
        n0 = len(rec['trials']); out = pref0(records, available, cores, arguments, options_, budget)
        smallest = min(r['memory_gib'] for r in records) if records else None
        iso = [r['frequency'] for r in records if r['memory_gib'] + smallest > available] if records else []
        rec['decision'].append(dict(serial=bool(out), available=available, cores=cores, budget=budget, funded_cpus=records[0]['cpus'] if records else None, isolated=iso,
                                    isolated_cost=sum(r['cost'] for r in records if r['frequency'] in iso), pool_cost=sum(r['cost'] for r in records), proposal_priced=len(rec['trials']) > n0,
                                    proposal_cost=sum(x['cost'] for x in rec['trials'][-1]['records']) if len(rec['trials']) > n0 else None))
        return out
    FS._prefer_serial_dense = pref
cp0 = FS.compute_parallel
def cp(*a_, **k_):
    out = cp0(*a_, **k_)
    if out is None and op.get('plan') == '1': raise Planned('sequential')
    return out
FS.compute_parallel = cp
if op.get('plan') == '1':
    def stop(*a_, **k_): raise Planned('pool')
    FS.mp.get_context = stop
fails = [v.split(':') for v in op.get('fail', '').split(';') if v]
if fails:
    single = solver.solve_monostatic_rcs_2d_single_polarization
    def channel(**unit):
        f = unit['frequencies_ghz'][0]; pol = unit['polarization']; mode = O.option('factorization'); rec['visits'].append([f, pol, mode])
        out = single(**unit)
        hit = [x for x in fails if float(x[0]) == f and x[1] == pol and (x[2] == '*' or mode in x[2].split(','))]
        if hit: raise dict(LinAlgError=np.linalg.LinAlgError, MemoryError=MemoryError)[hit[0][3]]('synthetic failure after the channel solve')
        return out
    solver.solve_monostatic_rcs_2d_single_polarization = channel
rec['local_calls'] = 0
try:
    from ghost_backend.execution import frequency_retry as FR
    sf0 = FR.solve_frequencies
    def sf(*a_, **k_): rec['local_calls'] += 1; return sf0(*a_, **k_)
    FR.solve_frequencies = sf
except ImportError: pass
t0 = time.perf_counter()
def complete(f, result):
    m = result['metadata']; sel = m.get('backend_selection') or {}
    rec['done'].append([f, time.perf_counter() - t0])
    rec['units'][str(f)] = dict(dofs=m['dense_largest_system'], mesh=m['mesh_strategy_used'], backend=m['linear_backend'], selected=sel.get('selected'), initial=sel.get('initial_selection'),
                                failed=[[x.get('backend'), x.get('error')] for x in sel.get('failed_attempts', [])], gate=m['quality_gate']['passed'], cond=m.get('condition_est_max'),
                                threads=m.get('execution_threads'), wall=m.get('execution_wall_seconds'), reservation=m.get('execution_memory_reservation_gib'))
rec['cpus'] = [O.fresh_cpu_budget(), O.blas_core_budget(), O.physical_core_count(), len(os.sched_getaffinity(0))]
try:
    with compact_samples(), O.execution_scope(opts, limit_blas=True):
        result = fresh_sweep.run_fresh(solver.solve_monostatic_rcs_2d, request, opts, 'double', False, frequency_workers=1 if ref else (op.get('workers', 'auto') if op.get('workers', 'auto') == 'auto' else int(op['workers'])),
                                       on_frequency_complete=complete)
    rec['seconds'] = time.perf_counter() - t0; rec['outcome'] = 'result'
    S_ = result['samples']
    expected = [(f, a, p) for f in fs for a in angles for p in ('VV', 'HH')]
    rec['grid_ok'] = [(s['frequency_ghz'], s['theta_inc_deg'], s['polarization']) for s in S_] == expected
    field = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in S_]).reshape(len(fs), len(angles), 2)
    np.save(os.path.join(outdir, tag + '.npy'), field); rec['digest'] = hashlib.sha256(field.tobytes()).hexdigest()
    m = result['metadata']; rec['plan'] = m['frequency_execution']; rec['mode'] = m['frequency_execution']['mode']; rec['gate'] = m['quality_gate']['passed']
    rec['profile'] = {k: v for k, v in (m.get('runtime_profile') or {}).items() if 'peak' in k or k == 'wall_seconds'}
except Planned as e:
    rec['outcome'] = 'planned'; rec['mode'] = 'parallel' if str(e) == 'pool' else 'sequential'; rec['seconds'] = time.perf_counter() - t0
except BaseException as e:
    rec['outcome'] = 'raised'; rec['exception'] = [type(e).__name__, str(e)[:400], [c.__name__ for c in type(e).__mro__][:4], hasattr(e, 'partial_result'), [f_.get('frequency_ghz') for f_ in getattr(e, 'failures', [])]]; rec['seconds'] = time.perf_counter() - t0
json.dump(rec, open(os.path.join(outdir, tag + '.json'), 'w'), default=lambda v: v.item() if hasattr(v, 'item') else str(v))
d = rec['decision'][-1] if rec['decision'] else {}
print(tag, rec['tree'], rec['outcome'], rec.get('mode'), '%.1fs' % rec['seconds'], 'cpus', rec['cpus'], 'workers', (rec['trials'][-1]['workers'] if rec['trials'] else None) if rec.get('mode') == 'parallel' else 1,
      'serial?', d.get('serial'), 'isolated', d.get('isolated'), 'units', [(k, v['dofs'], v['backend']) for k, v in rec['units'].items()], rec.get('exception', ''), flush=True)
