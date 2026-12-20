"""Independent Phase 4 harness: one fresh process per arm. Nothing in the product tree is edited; every
behaviour change is an in-memory wrapper made here.

usage: p4.py TREE SCENE ARM TAG OUTDIR [key=value ...]
  TREE   a worktree root (contains tools/GHOST)
  SCENE  fx:<name>            snapshot from the kit's fixtures/all.json (fixtures=<path>), read as data only
         air:<GHz>            product airfoil, exploratory global mesh, 20 panels per wavelength, no grading
         geo:<path>           any geometry file (units=meters|inches), f=<GHz> required
         n5sk:<path to n5.geo> nested dielectric, skewed, core loss -0.7, 1.27 GHz (transform re-typed from the handoff recipe)
  ARM    dense | standard | weighted | tight
  keys   p=1|2|3 (basis degree)  f=<GHz>  t=<threads>  angles=all|<N equally spaced, no 360>|list:a,b,c
         pw=<a>_<b>   research fit: normalized row multiplier ** a, column multiplier ** b   (D = 2_1.25, B = 2_1.5)
         seed=<int>|random   validation-row stream (random = product behaviour)        fitseed=<int>  cross-approximation seed
         save=1       compressed: keep every solution block, keyed by the SHA-256 of its right-hand side
         refs=tag,tag dense: audit those saved blocks against the original dense rows (my formulas, see audit())
         pol=TE|TM    dense: one polarisation per process (large systems)
         count=1      independent instrumentation of the hierarchical assembly (lists, ranks, guesses, entries)
         ppw=<N>      run-only mesh override, N panels per wavelength          proj=1  projection check on
"""
import os, sys, time, json, hashlib, resource, threading
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
tree, scene, arm, tag, outdir, *rest = sys.argv[1:]
op = dict(a.split('=', 1) for a in rest)
threads = int(op.get('t', 1))
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = str(threads)
dense = arm == 'dense'
os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_EXPERIMENT='weighted' if arm in ('weighted', 'tight') and 'tightstd' not in op else 'standard',
                  GHOST_HMATRIX_COATING_ACCURACY='tight' if arm == 'tight' else 'standard')
if arm == 'tight': os.environ['GHOST_HMATRIX_EXPERIMENT'] = op.get('tightfit', 'standard')
if 'proj' in op: os.environ['GHOST_HMATRIX_PROJECTION_CHECK'] = '1'
import numpy as np
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST'))
from ghost_backend.execution.options import execution_scope, validate_options
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.linalg import sweep
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S2

# ---- scene ------------------------------------------------------------------------------------------------------------------
kind, _, name = scene.partition(':')
units, base, f = op.get('units', 'meters'), None, None
if kind == 'fx':
    snap = json.load(open(op['fixtures']))[name]; f = 1.; base = os.path.join(tree, 'tools', 'GHOST')
elif kind == 'air':
    from ghost_backend.runs.exploratory import select_exploratory_mesh
    f = float(name); snap, base = load_geometry_snapshot(os.path.join(tree, 'tools', 'GHOST', 'ghost_backend', 'airfoil.geo'), {})
    snap, _, _ = select_exploratory_mesh(snap, f, mesh_mode='global', geometry_units='inches', material_base_dir=base, factorization='compressed',
                                         panels_per_wavelength=20, basis_order=1, mesh_grading=False, execution_overrides={})
    units = 'inches'
elif kind == 'geo':
    snap, base = load_geometry_snapshot(name, {})
elif kind == 'n5sk':
    snap, base = load_geometry_snapshot(name, {}); f = 1.27
    snap['dielectrics'][1][2] = '-0.7'
    for j, seg in enumerate(snap['segments']):
        for row in seg['point_pairs']:
            for q in ('1', '2'):
                x, y = row['x'+q], row['y'+q]
                row['x'+q] = x + .13*y + .75*x*y + .004*j
                row['y'+q] = y + .035*x - .33*x*y + .001*j
else:
    raise SystemExit('unknown scene')
if 'ppw' in op:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snap = specified_mesh_snapshot(snap, dict(panels_per_wavelength=float(op['ppw'])))
f = float(op.get('f', f)); deg = int(op.get('p', 1))
a = op.get('angles', 'all')
angles = list(range(361)) if a == 'all' else [float(v) for v in a[5:].split(',')] if a.startswith('list:') else np.linspace(0, 360, int(a), endpoint=False).tolist()
snapshot_hash = hashlib.sha256(json.dumps({k: v for k, v in snap.items() if k != 'source_path'}, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

settings = dict(assembly_threads=threads, blas_threads=threads, basis_order=deg, mesh_strategy='global', factorization='dense' if dense else 'compressed',
                angle_batch_size=int(op.get('batch', 256)), rhs_compression='off' if dense else op.get('rhs', 'auto'), dense_residual_storage=op.get('resid', 'auto'))
if kind == 'air':
    settings.update(mesh_grading=False, enforce_mesh_density=False)
    if dense: settings['dense_residual_storage'] = 'memory'
settings = validate_options(settings)
rec = dict(tree=os.path.basename(tree.rstrip('/')), scene=scene, arm=arm, tag=tag, options=op, f=f, p=deg, angles=len(angles), snapshot=snapshot_hash)

# ---- research wrappers (compressed arms only) -----------------------------------------------------------------------------------
if not dense:
    if op.get('seed', 'random') != 'random':
        import random
        from types import SimpleNamespace
        hm.secrets = SimpleNamespace(randbits=random.Random(int(op['seed'])).getrandbits)
    if 'fitseed' in op:
        init0 = hm.HMatrixOperator.__init__
        def init1(self, *a_, **k_):
            if len(a_) < 8: k_.setdefault('seed', int(op['fitseed']))
            init0(self, *a_, **k_)
        hm.HMatrixOperator.__init__ = init1
    if 'pw' in op:
        pa, pb = map(float, op['pw'].split('_')); base_scales = hm._fit_scales; seen = rec.setdefault('fit_multipliers', [])
        def powered(target):
            rows, cols = base_scales(target)
            rw, cw = rows/target.compression_rows, cols/target.compression_columns      # the normalized multipliers of the weighted fit
            seen.append([float(rw.min()), float(rw.max()), float(cw.min()), float(cw.max())])
            return target.compression_rows*rw**pa, target.compression_columns*cw**pb
        hm._fit_scales = powered
    if 'count' in op:
        lock = threading.Lock(); ev = rec.setdefault('assembly', dict(cross=[], exact=[], pilots=[], fetch_entries=0, fetch_calls=0))
        c0, e0, f0 = hm.cross_approximation, hm._compress_exact_list, hm._Fetcher.__call__
        def cross(rows, columns, shape, tolerance, start_rank, rng, max_rank=None, **k_):
            res = c0(rows, columns, shape, tolerance, start_rank, rng, max_rank, **k_)
            with lock: ev['cross'].append([int(shape[0]), int(shape[1]), int(start_rank), [int(u.shape[1]) for u, v in res[0]]])
            return res
        def exact(value, rows, columns, tail):
            u, v = e0(value, rows, columns, tail)
            with lock: ev['exact'].append([int(value.shape[0]), int(value.shape[1]), None if v is None else int(v.shape[0])])
            return u, v
        def fetch(self, rows, cols):
            out = f0(self, rows, cols)
            with lock: ev['fetch_entries'] += int(np.size(rows))*int(np.size(cols)); ev['fetch_calls'] += 1
            return out
        hm.cross_approximation, hm._compress_exact_list, hm._Fetcher.__call__ = cross, exact, fetch
        if hasattr(hm, '_pilot_guesses'):
            g0 = hm._pilot_guesses
            def guesses(previous, finer, shapes):
                shapes = list(shapes); res = g0(previous, finer, shapes)
                with lock: ev['pilots'].append([int(previous), None if finer is None else int(finer), [[int(v) for v in s] for s in shapes], {int(k): int(v) for k, v in res.items()}])
                return res
            hm._pilot_guesses = guesses

# ---- solution capture / dense audit ------------------------------------------------------------------------------------------
xdir = os.path.join(outdir, 'x'); os.makedirs(xdir, exist_ok=True)
def audit(A, x, b, scaling, norm_inf):
    """Per-column errors against the ORIGINAL dense rows, written from the definitions:
    physical     max|r| / (||A||inf max|x| + max|b|)
    equilibrated sum(|r|/R) / (N1 sum(|x| C) + sum(|b|/R))   with the dense factor's equilibration (R, C, N1)
    rowwise      max_i |r_i| / ((|A||x|)_i + |b_i|)          componentwise (Oettli-Prager), no scaling involved"""
    r = b - A@x
    phys = np.abs(r).max(axis=0)/(norm_inf*np.abs(x).max(axis=0) + np.abs(b).max(axis=0))
    R, C, N1 = scaling
    eq = (np.abs(r)/R[:, None]).sum(axis=0)/(N1*(np.abs(x)*C[:, None]).sum(axis=0) + (np.abs(b)/R[:, None]).sum(axis=0))
    return r, phys, eq
state = dict(i=0, absA=None)
orig_solve = sweep.solve
def solve(fac, rhs, *a_, **k_):
    x = orig_solve(fac, rhs, *a_, **k_)
    key = hashlib.sha256(np.ascontiguousarray(rhs).tobytes()).hexdigest()
    # both polarisations can receive byte-identical right-hand sides: number the occurrences (TE first, then TM)
    occ = state.setdefault('seen', {}); nth = occ.get(key, 0) + (1 if op.get('pol') == 'TM' and op.get('samerhs', '1') == '1' else 0); occ[key] = occ.get(key, 0) + 1
    key = '%s_%d' % (key, nth)
    rec.setdefault('order', []).append([key[:10]+key[-2:], type(fac).__name__, id(fac) % 100000])
    if not dense:
        if 'save' in op:
            d = os.path.join(xdir, tag); os.makedirs(d, exist_ok=True); np.save(os.path.join(d, key+'.npy'), x)
        rec.setdefault('rhs_keys', []).append(key)
    else:
        A = fac.a; n = A.shape[0]
        if state.get('fac') is not fac:
            state['fac'] = fac; step = max(1, (64 << 20)//(16*n)); ninf = 0.; n1 = np.zeros(n); R, C, N1 = fac._condition_scaling
            for s in range(0, n, step):
                blk = np.abs(np.asarray(A[s:s+step])); ninf = max(ninf, float(blk.sum(axis=1).max())); n1 += (blk/R[s:s+step, None]).sum(axis=0)
            state['ninf'] = ninf; state['n1'] = float((n1/C).max())
            rec.setdefault('matrix', []).append(dict(n=int(n), norm_inf_mine=ninf, norm_inf_product=float(fac.matrix_inf), eq_norm1_mine=state['n1'], eq_norm1_product=float(N1)))
        ninf = state['ninf']; scaling = fac._condition_scaling
        def one(v, label):
            r, ph, eq = audit(A, v, rhs, scaling, ninf)
            row = None
            if 'rowwise' in op:
                den = np.zeros(r.shape); step = max(1, (64 << 20)//(16*n))
                for s in range(0, n, step): den[s:s+step] = np.abs(np.asarray(A[s:s+step]))@np.abs(v)
                den += np.abs(rhs); row = (np.abs(r)/np.where(den > 0, den, 1)).max(axis=0).tolist()
            pp, pe = fac.backward_errors_by_column(v, rhs, r)                      # product's own figures, for cross-checking mine
            rec.setdefault('checks', {}).setdefault(label, []).append(dict(key=key, physical=ph.tolist(), equilibrated=eq.tolist(), rowwise=row,
                product_physical_maxdiff=float(np.max(abs(pp-ph)/np.maximum(ph, 1e-300))), product_equilibrated_maxdiff=float(np.max(abs(pe-eq)/np.maximum(eq, 1e-300))),
                zero_rhs_rows=int((~np.any(rhs != 0, axis=1)).sum())))
        one(x, 'dense')
        for t in filter(None, op.get('refs', '').split(',')):
            p_ = os.path.join(xdir, t, key+'.npy')
            if os.path.exists(p_): one(np.load(p_), t)
            else: rec.setdefault('missing', []).append([t, key])
    state['i'] += 1
    return x
sweep.solve = solve

start = time.perf_counter(); cpu = time.process_time()
with execution_scope(settings, limit_blas=True), compact_samples(), linear_precision('double'):
    kw = dict(geometry_units=units, material_base_dir=base, strict_quality_gate=False, compute_condition_number=True)
    if 'pol' in op:
        res = S2.solve_monostatic_rcs_2d_single_polarization(snap, [f], angles, op['pol'], **kw)
    else:
        res = S2.solve_monostatic_rcs_2d(snap, [f], angles, **kw)
elapsed = time.perf_counter() - start
m = res['metadata']
fields = np.array([complex(v['rcs_amp_real'], v['rcs_amp_imag']) for v in res['samples']]).reshape(len(angles), -1)
rec.update(seconds=elapsed, cpu=time.process_time()-cpu, rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, backend=m['linear_backend'], dofs=m['dense_largest_system'],
           cond=m['condition_est_max'], gate=m['quality_gate']['passed'], stages=m['runtime_profile']['stage_seconds'], digest=hashlib.sha256(fields.tobytes()).hexdigest(),
           pols=[v.get('polarization') for v in res['samples'][:fields.shape[1]]], warnings=[str(w)[:300] for w in (m.get('warnings') or [])][:10],
           selection=m.get('backend_selection'))
if not dense:
    cs = m.get('compressed_factors') or []
    rec['operators'] = [{k: v for k, v in c['compressed'].items() if type(v) in (int, bool, float, str)} for c in cs]
    rec['preconditioners'] = [[{k: v for k, v in q.items() if type(v) in (int, bool, float, str)} for q in c.get('preconditioners', [])] for c in cs]
    rec['factor_summary'] = [{k: v for k, v in c.items() if type(v) in (int, bool, float, str)} for c in cs]
np.save(os.path.join(outdir, tag+'.npy'), fields)
json.dump(rec, open(os.path.join(outdir, tag+'.json'), 'w'), default=lambda v: v.item() if hasattr(v, 'item') else str(v))
ops = rec.get('operators') or [{}]
print(tag, rec['backend'], 'gate', rec['gate'], 'dofs', rec['dofs'], '%.1fs' % elapsed, 'rss %.0f' % rec['rss_mib'], 'retained MiB', [round(o.get('retained_bytes', 0)/2**20, 1) for o in ops],
      'dense lists', [o.get('dense_interaction_lists') for o in ops], 'rank', [o.get('max_rank') for o in ops], 'coef', [o.get('geometry_coefficients') for o in ops], rec['digest'][:12], flush=True)
