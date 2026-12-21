"""Reviewer's sweep driver (G2D-0021): one fresh 1-10 GHz monostatic sweep through the product's own run_fresh on a chosen tools/GHOST tree.
usage: sw.py TREE GEOMETRY.geo CAP_GIB TAG OUTDIR [FREQS]
Records wall time, the planner's pool width and grants, each frequency's size, backend and failed attempts, sampled peak RSS of the process tree, and the fields."""
import sys, os, time, json, hashlib, threading
tree, geo, cap, tag, out = sys.argv[1:6]; freqs = [float(v) for v in (sys.argv[6] if len(sys.argv) > 6 else '1,2,3,4,5,6,7,8,9,10').split(',')]
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
sys.path.insert(0, tree)
import numpy as np, psutil
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d as solver
from ghost_backend.twod.samples import compact_samples
assert os.path.realpath(fs.__file__).startswith(os.path.realpath(tree))
s, d = load_geometry_snapshot(geo, {})
angles = [float(a) for a in range(361)]
args = dict(geometry_snapshot=s, material_base_dir=d, geometry_units='meters', frequencies_ghz=freqs, elevations_deg=angles, strict_quality_gate=False, compute_condition_number=True)
options = dict(automatic_options(float(cap)), mesh_strategy='global', assembly_threads=4, blas_threads=4, angle_batch_size=256, rhs_compression='auto', factorization='automatic')
rec = dict(tag=tag, cap=float(cap), plans=[], finished=[]); p = fs._plan
def plan(*a, **kw):
    jobs = p(*a, **kw); extra = 0.
    if os.environ.get('SW_PAD') and not os.environ.get('SW_WORKERS') and not a[2] and len(jobs) == len(freqs): extra = pad(jobs, a[4], a[5])
    rec.setdefault('extra', []).append(extra); rec['plans'].append(dict(workers=a[4], available=a[5], jobs=[dict(f=z['frequency'], grant=z['memory_gib'], cost=z.get('cost'), backend=(z.get('selection') or {}).get('selected')) for z in jobs])); return jobs
fs._plan = plan
KIT = os.environ.get('SW_KIT')
if KIT:
    sys.path.insert(1, KIT); from slack import pad
    if os.environ.get('SW_TRACE'):
        import job, tempfile; os.environ['TRACE'] = tempfile.mkdtemp(prefix='trace-', dir=out); os.environ['HEAP_PROBE'] = '1' if os.environ.get('SW_TRIM') else '0'
        submit = fs.ProcessPoolExecutor.submit
        fs.ProcessPoolExecutor.submit = lambda self, fn, *args, **kw: submit(self, job.worker if fn is fs._compute else fn, *args, **kw)
def done(f, r):
    m = r['metadata']; bs = m.get('backend_selection', {})
    rec['finished'].append(dict(f=f, t=time.perf_counter() - start, n=m.get('dense_largest_system'), backend=m.get('linear_backend'), selected=bs.get('selected'), failed=len(bs.get('failed_attempts', []) or []),
                                gate=bool(m['quality_gate']['passed']), cond=m.get('condition_est_max')))
stop = threading.Event(); peak = [0.0]
def monitor():
    me = psutil.Process()
    while not stop.is_set():
        tot = 0
        for q in [me] + me.children(recursive=True):
            try: tot += q.memory_info().rss
            except psutil.Error: pass
        peak[0] = max(peak[0], tot/2**20); stop.wait(.25)
th = threading.Thread(target=monitor, daemon=True); th.start(); start = time.perf_counter()
try:
    with execution_scope(options, limit_blas=True), compact_samples():
        r = run_fresh(solver, args, options, 'double', False, frequency_workers=(int(os.environ['SW_WORKERS']) if os.environ.get('SW_WORKERS') else 'auto'), on_frequency_complete=done)
finally:
    stop.set(); th.join()
rec['wall'] = time.perf_counter() - start; v = r['samples']
assert [(a['frequency_ghz'], a['theta_inc_deg'], a['polarization']) for a in v] == [(f, x, q) for f in freqs for x in angles for q in ('VV', 'HH')]
x = np.array([complex(a['rcs_amp_real'], a['rcs_amp_imag']) for a in v]).reshape(len(freqs), 361, 2); assert np.isfinite(x).all()
ex = r['metadata'].get('frequency_execution', {})
rec.update(peak_mib=peak[0], digest=hashlib.sha256(x.tobytes()).hexdigest(), per_frequency_digest=[hashlib.sha256(x[i].tobytes()).hexdigest()[:16] for i in range(len(freqs))], gates=all(q['gate'] for q in rec['finished']),
           execution={k: ex[k] for k in ex if isinstance(ex[k], (int, float, str, bool))})
rec['scratch'] = os.environ.get('TMPDIR')
if os.environ.get('TRACE'):
    import glob; rec['jobs'] = [json.load(open(f)) for f in sorted(glob.glob(os.environ['TRACE'] + '/*.json'))]
rec['finished'].sort(key=lambda q: q['f']); np.save(os.path.join(out, tag + '.npy'), x); json.dump(rec, open(os.path.join(out, tag + '.json'), 'w'))
print(tag, 'wall %.2f' % rec['wall'], 'peak %.0f' % peak[0], 'pool', [q['workers'] for q in rec['plans']][-1:], 'n', [q['n'] for q in rec['finished']], 'backends', sorted({q['backend'] for q in rec['finished']}), 'failed attempts', sum(q['failed'] for q in rec['finished']), 'gates', rec['gates'], flush=True)
