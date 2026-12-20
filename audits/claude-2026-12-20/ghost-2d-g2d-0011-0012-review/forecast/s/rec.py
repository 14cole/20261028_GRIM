"""Failure injection and boundary checks for direct Automatic monostatic sweeps (review of draft #78).
usage: rec.py TREE TAG OUTDIR key=value ...     one scenario per process; product code is not modified (in-memory wrappers only)
keys  fs=1,0.8,1.3,0.9,1.15   request order            size=14 segment sizing        angles=N (equally spaced) | list:a,b
      mesh=global|adaptive    ref=<GHz> common mesh reference      disp=1 frequency-dependent material tables (mat/*.csv)
      prof=auto|dense|compressed   budget=<GiB>   plan=natural|forced (forced: dense first, compressed retry, as in the draft's tests)
      api=mono|cert|bist|single    fail=<f>:<pol>:<modes|*>:<Exception>[:before][;...]   inject in the named channel when the active backend matches
      abort=<f>:<pol>          set the abort event when that channel finishes        cb=<n>:<Exception> progress callback raises at its n-th call
      cbabort=<n>              progress callback sets the abort event at its n-th call
      save=1 keep every solution block (for the dense audit)       refs=TAG,TAG dense run audits those blocks against its own rows
"""
import os, sys, json, time, hashlib, threading, pickle, traceback
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
tree, tag, outdir, *rest = sys.argv[1:]
op = dict(a.split('=', 1) for a in rest)
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = op.get('t', '1')
os.environ['GHOST_2D_MIRROR_LU'] = '0'
here = os.path.dirname(os.path.abspath(__file__))
import numpy as np
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST'))
from ghost_backend.execution import options, selection, fresh_sweep
from ghost_backend.execution.errors import BackendNumericalError, OperatorIntegrityError
from ghost_backend.linalg import sweep
from ghost_backend.twod import solver, checkpoints
from scripts.benchmark_twod_asymmetric import geometry
try:
    from ghost_backend.execution import frequency_retry
except ImportError:
    frequency_retry = None

if op.get('geo', '').startswith('file:'):
    from ghost_backend.runs.inputs import load_geometry_snapshot
    snap, base = load_geometry_snapshot(op['geo'][5:], {}); units = 'meters'
else:
    snap, base, _, units = geometry(op.get('geo', 'rotated80'))
    for seg in snap['segments']: seg['properties'][1] = op.get('size', '14')
if op.get('disp') == '1':
    base = os.path.join(here, '..', 'mat'); snap['dielectrics'] = [['1', 'disp1.csv'], ['2', 'disp2.csv']]
fs = [float(v) for v in op.get('fs', '1,0.8,1.3,0.9,1.15').split(',')]
a = op.get('angles', '36')
angles = [float(v) for v in a[5:].split(',')] if a.startswith('list:') else np.linspace(0, 360, int(a), endpoint=False).tolist()
prof = op.get('prof', 'auto'); threads = int(op.get('t', 1))
profile = dict(options.automatic_options(float(op['budget']) if 'budget' in op else 2.), mesh_strategy=op.get('mesh', 'global'), assembly_threads=threads, blas_threads=threads)
if prof != 'auto': profile.update(factorization=prof)
if prof == 'dense': profile.update(rhs_compression='off')
rec = dict(tree=os.path.basename(tree.rstrip('/')), tag=tag, options=op, frequencies=fs, angles=angles, visits=[], scopes=[], retained=[], solves=[], progress=[])

EXC = dict(LinAlgError=np.linalg.LinAlgError, BackendNumericalError=BackendNumericalError, MemoryError=MemoryError, OperatorIntegrityError=OperatorIntegrityError,
           OSError=OSError, ValueError=ValueError, RuntimeError=RuntimeError, FloatingPointError=FloatingPointError, ZeroDivisionError=ZeroDivisionError,
           KeyboardInterrupt=KeyboardInterrupt, InterruptedError=InterruptedError, TypeError=TypeError)
fails = [v.split(':') for v in op.get('fail', '').split(';') if v]
abort_at = op.get('abort', '').split(':') if 'abort' in op else None
event = threading.Event() if (abort_at or 'cbabort' in op or op.get('event') == '1') else None
cur = dict(pol=None, f=None, mode=None)
single = solver.solve_monostatic_rcs_2d_single_polarization
def channel(**unit):
    f = unit['frequencies_ghz'][0]; pol = unit['polarization']; mode = options.option('factorization')
    cur.update(pol=pol, f=f, mode=mode); rec['visits'].append([f, pol, mode])
    hit = [x for x in fails if float(x[0]) == f and x[1] == pol and (x[2] == '*' or mode in x[2].split(','))]
    if hit and len(hit[0]) > 4 and hit[0][4] == 'before': raise EXC[hit[0][3]]('synthetic failure before the channel solve')
    out = single(**unit)
    if abort_at and float(abort_at[0]) == f and abort_at[1] == pol: event.set()
    if hit:
        if len(hit[0]) > 4 and hit[0][4] == 'once': fails.remove(hit[0])
        raise EXC[hit[0][3]]('synthetic failure after the channel solve')
    return out
solver.solve_monostatic_rcs_2d_single_polarization = channel

# memory scopes and retained-result accounting (record only)
def wrap_scope(module):
    orig = module.frequency_memory_scope
    def scope(initial, retained):
        row = dict(initial=initial, retained=retained, live=solver._solve_memory_limit_gb()); rec['scopes'].append(row)
        cm = orig(initial, retained); return cm
    module.frequency_memory_scope = scope
wrap_scope(fresh_sweep)
if frequency_retry is not None: wrap_scope(frequency_retry)
orig_ret = checkpoints._retained_sweep_bytes
def retained(results, **kw):
    v = orig_ret(results, **kw)
    try: mine = sum(len(pickle.dumps({k: r[k] for k in ('samples', 'co_solved_samples')}, protocol=4)) + len(json.dumps(r.get('metadata'), default=str)) for r in results.values())
    except Exception as e: mine = repr(e)
    rec['retained'].append(dict(frequencies=list(results), product_bytes=int(v), pickled_bytes=mine)); return v
checkpoints._retained_sweep_bytes = retained
calls = dict(local=0)
if frequency_retry is not None:
    o_sf = frequency_retry.solve_frequencies
    def counted(*a_, **k_): calls['local'] += 1; return o_sf(*a_, **k_)
    frequency_retry.solve_frequencies = counted

# --- additions for the review of the preflight correction (G2D-0008) ---
rec['preflight'] = dict(seconds=None, selects=[], estimate=None)
if frequency_retry is not None and hasattr(frequency_retry, '_preflight'):
    o_pf = frequency_retry._preflight; o_sel = selection.select_backend; inpf = [False]
    def pf(*a_, **k_):
        inpf[0] = True; t_ = time.perf_counter()
        try: o_pf(*a_, **k_)
        finally: inpf[0] = False; rec['preflight']['seconds'] = time.perf_counter() - t_; rec['preflight']['visits_before_end'] = len(rec['visits'])
        if op.get('planonly') == '1': raise KeyboardInterrupt('planned')
    def sel(arguments, *a_, **k_):
        if not inpf[0]: return o_sel(arguments, *a_, **k_)
        n_ = len(rec['preflight']['selects']) + 1
        if 'selabort' in op and n_ == int(op['selabort']): event.set()
        if 'selfail' in op and n_ == int(op['selfail'].split(':')[0]): raise EXC[op['selfail'].split(':')[1]]('synthetic planning failure')
        t_ = time.perf_counter(); out = o_sel(arguments, *a_, **k_)
        row = dict(f=arguments['frequencies_ghz'][0], s=time.perf_counter() - t_, selected=(out or {}).get('selected') if isinstance(out, dict) else None)
        try:
            fc = out.get('forecast') or {}; row['dofs'] = max(m_.get('system_dofs', 0) for m_ in fc.get('meshes', [])) if fc.get('meshes') else None; row['peak'] = out.get('peak_gb', out.get('peak_gib'))
        except Exception as e_: row['err'] = repr(e_)[:80]
        if n_ <= 60 or n_ % 50 == 0: rec['preflight']['selects'].append(row)
        else: rec['preflight']['selects'].append(dict(f=row['f'], s=row['s']))
        return out
    frequency_retry._preflight = pf; selection.select_backend = sel
    o_est = frequency_retry._result_estimate; rec['preflight']['estimates'] = []; rec['preflight']['kinds'] = []
    def est(n_, plan_, *a_, **k_):
        v = o_est(n_, plan_, *a_, **k_)
        hm = plan_['selected'] == 'compressed' and bool(plan_['candidates']['compressed'].get('hmatrix'))
        forms = sorted({str(m_.get('formulation')) for m_ in plan_.get('meshes', ())})
        pol = op.get('meta', 'base')            # reviewer's own pricing variants (in memory only): scoped = +8 KiB for hierarchical multi_region; flatN = N KiB for every hierarchical plan
        if pol == 'scoped' and hm and 'multi_region' in forms: v += 8192
        elif pol.startswith('flat') and hm: v += 1024*(int(pol[4:]) - 192)
        rec['preflight']['estimates'].append(int(v)); rec['preflight']['kinds'].append(('h' if hm else plan_['selected'][0]) + ':' + ','.join(forms)); return v
    frequency_retry._result_estimate = est
    try:
        n_ang = 36 if 'angles' not in op else (len(op['angles'][5:].split(',')) if op['angles'].startswith('list:') else int(op['angles']))
        rec['preflight']['estimate'] = None  # filled inside the compact scope below
    except Exception: pass

# solution capture / dense audit
xdir = os.path.join(outdir, 'x'); dense_ref = prof == 'dense' and 'refs' in op
orig_solve = sweep.solve; counter = {}
def audit(A, x, b, scaling, ninf):
    r = b - A@x
    phys = np.abs(r).max(axis=0)/(ninf*np.abs(x).max(axis=0) + np.abs(b).max(axis=0))
    Rr, C, N1 = scaling
    eq = (np.abs(r)/Rr[:, None]).sum(axis=0)/(N1*(np.abs(x)*C[:, None]).sum(axis=0) + (np.abs(b)/Rr[:, None]).sum(axis=0))
    den = np.abs(A)@np.abs(x) + np.abs(b); row = (np.abs(r)/np.where(den > 0, den, 1)).max(axis=0)
    return phys, eq, row
def solve(fac, rhs, *a_, **k_):
    x = orig_solve(fac, rhs, *a_, **k_)
    if cur['f'] is None: return x          # paths that do not pass through the monostatic channel wrapper (bistatic)
    h = hashlib.sha256(np.ascontiguousarray(rhs).tobytes()).hexdigest()[:24]; key = '%s_%s_%g' % (h, cur['pol'], cur['f'])
    n = counter[key] = counter.get(key, 0) + 1
    row = dict(key=key, f=cur['f'], pol=cur['pol'], mode=cur['mode'], factor=type(fac).__name__, n=int(rhs.shape[0]), columns=int(rhs.shape[1]) if rhs.ndim > 1 else 1, nth=n)
    rec['solves'].append(row)
    if op.get('save') == '1':
        d = os.path.join(xdir, tag); os.makedirs(d, exist_ok=True); np.save(os.path.join(d, '%s_%s_%d.npy' % (key, cur['mode'], n)), x)
    if dense_ref:
        A = np.asarray(fac.a); ninf = float(np.abs(A).sum(axis=1).max()); row['norm_inf_product'] = float(fac.matrix_inf); row['norm_inf_mine'] = ninf
        import glob
        def one(v, label):
            ph, eq, rw = audit(A, v.reshape(rhs.shape), rhs, fac._condition_scaling, ninf)
            row.setdefault('checks', {})[label] = dict(physical=float(ph.max()), equilibrated=float(eq.max()), rowwise=float(rw.max()), columns=int(ph.size), miss=int(((ph > 1e-12) | (eq > 1e-12)).sum()))
        one(x, 'dense')
        for t in op['refs'].split(','):
            found = sorted(glob.glob(os.path.join(xdir, t, key + '_*.npy')))
            if not found: row.setdefault('missing', []).append(t)
            for p_ in found: one(np.load(p_), t + ':' + os.path.basename(p_)[len(key)+1:-4])
    return x
sweep.solve = solve

ncb = [0]
def progress(done, total, text):
    ncb[0] += 1; rec['progress'].append([int(done), int(total), str(text)[:70]])
    if 'cbabort' in op and ncb[0] == int(op['cbabort']): event.set()
    if 'cb' in op and ncb[0] == int(op['cb'].split(':')[0]): raise EXC[op['cb'].split(':')[1]]('synthetic callback failure')

api = op.get('api', 'mono'); kw = dict(geometry_units=units, material_base_dir=base, execution_options=profile)
if 'ref' in op: kw['mesh_reference_ghz'] = float(op['ref'])
if event is not None: kw['abort_event'] = event
if 'cb' in op or 'cbabort' in op or op.get('progress') == '1': kw['progress_callback'] = progress
if 'strict' in op: kw['strict_quality_gate'] = op['strict'] == '1'
def describe(result):
    m = result['metadata']; S_ = result['samples']
    grid = [[s['frequency_ghz'], s.get('theta_inc_deg', s.get('theta_scat_deg')), s['polarization']] for s in S_]
    field = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in S_])
    co = {p: [[s['frequency_ghz'], s.get('theta_inc_deg'), complex(s['rcs_amp_real'], s['rcs_amp_imag'])] for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')} if 'co_solved_samples' in result else {}
    per = m.get('frequency_metadata') or []
    def unit(v):
        mm = v.get('metadata', v); sel = mm.get('backend_selection') or {}
        return dict(frequency=v.get('frequency_ghz', mm.get('frequency_ghz')), backend=mm.get('linear_backend'), dofs=mm.get('dense_largest_system'), selected=sel.get('selected'), initial=sel.get('initial_selection'),
                    failed_attempts=[[x.get('backend'), x.get('error')] for x in sel.get('failed_attempts', [])], retry_order=sel.get('retry_order'), mesh_reference=mm.get('mesh_reference_ghz'), gate=(mm.get('quality_gate') or {}).get('passed'),
                    panels=mm.get('panel_count', mm.get('panels')), mesh_strategy=mm.get('mesh_strategy_used'), reservation=mm.get('execution_memory_reservation_gib'), integrity=sel.get('integrity_tile_retry'), sheet=sel.get('sheet_tile_retry'))
    return dict(grid=grid, field=field, co=co, meta=dict(quality_gate=m.get('quality_gate'), incomplete=m.get('incomplete'), failed_frequencies=m.get('failed_frequencies'), requested=m.get('requested_frequencies_ghz'),
                frequency_execution=m.get('frequency_execution'), backend_selection={k: v for k, v in (m.get('backend_selection') or {}).items() if k in ('requested', 'selected', 'choices', 'reason', 'initial_selection', 'retry_order')},
                linear_backend=m.get('linear_backend'), dofs=m.get('dense_largest_system'), mesh_reference=[m.get('mesh_reference_ghz'), m.get('mesh_reference_ghz_min'), m.get('mesh_reference_ghz_max')], units=[unit(v) for v in per],
                solver_method=m.get('solver_method'), reservation=m.get('execution_memory_reservation_gib'), keys=sorted(m)[:0]))
def store(name, d):
    np.save(os.path.join(outdir, '%s.%s.npy' % (tag, name)), d['field'])
    rec[name] = dict(grid=d['grid'], meta=d['meta'], digest=hashlib.sha256(d['field'].tobytes()).hexdigest(),
                     co_matches_samples={p: [[f_, a_] for f_, a_, _ in d['co'][p]] == [[g[0], g[1]] for g in d['grid'] if g[2] == p]
                                         and np.array_equal(np.array([v for _, _, v in d['co'][p]]), d['field'][[i for i, g in enumerate(d['grid']) if g[2] == p]]) for p in d['co']})
start = time.perf_counter()
try:
    plan = dict(requested='adaptive', selected='dense', retry_order=['compressed'])
    from contextlib import nullcontext
    from ghost_backend.twod import samples as _samples
    with (selection.batch_selection_scope(plan) if op.get('plan') == 'forced' else nullcontext()), (_samples._COMPACT.override(True) if op.get('compact') == '1' else nullcontext()):
        if api == 'mono': res = solver.solve_monostatic_rcs_2d(snap, np.array(fs), angles, **kw)
        elif api == 'single': res = solver.solve_monostatic_rcs_2d(snap, fs[:1], angles, **kw)
        elif api == 'cert': res = solver.solve_monostatic_rcs_2d_certified(snap, fs, angles, **kw)
        elif api == 'bist': res = solver.solve_bistatic_rcs_2d(snap, fs, angles[:3], angles, **{k: v for k, v in kw.items()})
    rec['outcome'] = 'result'; store('result', describe(res))
except BaseException as e:
    rec['outcome'] = 'raised'; chain = []; x = e
    while x is not None and len(chain) < 6: chain.append([type(x).__name__, str(x)[:160]]); x = x.__cause__ or x.__context__
    rec['exception'] = dict(type=type(e).__name__, mro=[c.__name__ for c in type(e).__mro__][:5], message=str(e)[:300], chain=chain, failures=[{k: (v if k != 'diagnostics' else bool(v)) for k, v in f_.items()} for f_ in getattr(e, 'failures', [])] if hasattr(e, 'failures') else None,
                            has_partial=hasattr(e, 'partial_result'), partial_none=getattr(e, 'partial_result', 0) is None, tb=traceback.format_exc()[-700:] if op.get('tb') == '1' else None)
    part = getattr(e, 'partial_result', None)
    if isinstance(part, dict): store('partial', describe(part))
rec.update(seconds=time.perf_counter() - start, local_calls=calls['local'], options_after=options.current_options() is None, abort_set=event.is_set() if event is not None else None)
json.dump(rec, open(os.path.join(outdir, tag + '.json'), 'w'), default=lambda v: v.item() if hasattr(v, 'item') else str(v))
r_ = rec.get('result') or rec.get('partial') or {}
print(tag, rec['tree'], rec['outcome'], (rec.get('exception') or {}).get('type', ''), '%.1fs' % rec['seconds'], 'visits', len(rec['visits']), 'local', calls['local'], 'units', [(u['frequency'], u['backend'], u['dofs']) for u in (r_.get('meta') or {}).get('units', [])][:6], (r_.get('digest') or '')[:10], flush=True)
