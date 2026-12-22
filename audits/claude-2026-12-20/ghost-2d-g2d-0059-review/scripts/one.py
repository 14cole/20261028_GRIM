"""One fresh-process solve. usage: one.py TREE MYSRC CASE MODE REP OUTDIR ARM KERNEL_DIR
ARM: base | radial (G2D-0051 endpoint pairs) | stream (G2D-0059 regular pairs) | joint (both).
MODE: time | capture (save delivered solution batches) | direct (dense, direct RHS; audits every captured batch in OUTDIR on all rows).
Environment: FITSEED=1 also offsets the hierarchical fit seed by REP, FORCE=1 forces compression, THREADS=n, NOLIB=1 makes the native routine unavailable."""
import sys, json, time, resource, hashlib, types, glob, os
t_proc = time.perf_counter()
tree, mysrc, case, mode, rep, out, arm, kdir = sys.argv[1:]; rep = int(rep)
sys.path.insert(0, tree); sys.path.insert(0, mysrc); sys.path.insert(0, kdir)
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.compressed import hmatrix
from ghost_backend.linalg import sweep
import shapes59 as big
deg = 2 if case.endswith('.p2') else 1; name = case[:-3] if deg == 2 else case
ghz, cap = big.SPEC[name]; scene = build_geometry_snapshot(*parse_geometry(big.text(name)))
seeds = []
def draw(bits): seeds.append(7300100+100*rep+len(seeds)); return seeds[-1]
hmatrix.secrets = types.SimpleNamespace(randbits=draw)
used = regular = None
if os.environ.get('FITSEED'):
    first = hmatrix.HMatrixOperator.__init__
    def init(self, *a, **kw): kw['seed'] = 20261017+rep; return first(self, *a, **kw)
    hmatrix.HMatrixOperator.__init__ = init
if arm in ('radial', 'joint'):
    import radial; radial.install(); used = radial.counter
if arm in ('stream', 'joint'):
    import panels
    if os.environ.get('NOLIB'): panels.native = None; panels.op._integrate_linear_pairs_box_sk_batched = panels.adapter
    else: panels.install()
    regular = panels.calls
threads = int(os.environ.get('THREADS', '1'))
opt = dict(automatic_options(cap), assembly_threads=threads, blas_threads=threads, basis_order=deg, mesh_strategy='global', angle_batch_size=256)
if os.environ.get('FORCE') and mode != 'direct': opt.update(factorization='compressed', rhs_compression='auto')
tag = case; batches = []
if mode == 'direct':
    opt = dict(automatic_options(13.), assembly_threads=4, blas_threads=4, basis_order=deg, mesh_strategy='global', angle_batch_size=256, factorization='dense', rhs_compression='off', dense_residual_storage='memory')
if mode in ('capture', 'direct'):
    osolve = sweep.solve
    def hook(fac, rhs, *a, **k):
        i = len(batches); x = osolve(fac, rhs, *a, **k); row = dict(shape=list(rhs.shape), b=hashlib.sha256(np.asarray(rhs).tobytes()).hexdigest())
        if mode == 'capture': np.save('%s/x-%s-%s.%d-%d.npy' % (out, tag, arm, rep, i), x)
        else:
            for f in sorted(glob.glob('%s/x-%s-*-%d.npy' % (out, tag, i))):
                c = np.load(f); p, e = fac.backward_errors_by_column(c, rhs, rhs-fac.a@c)
                row[os.path.basename(f).split('-')[-2]] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
        batches.append(row); return x
    sweep.solve = hook
t = time.perf_counter()
with execution_scope(opt, limit_blas=mode != 'direct'), compact_samples():
    r = solve_monostatic_rcs_2d(scene, [ghz], list(range(361)), geometry_units='meters', strict_quality_gate=mode != 'direct', compute_condition_number=True)
wall = time.perf_counter()-t; m = r['metadata']
F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(361, 2)
if mode != 'time': np.save('%s/f-%s-%s.%d-%s.npy' % (out, tag, arm, rep, mode), F)
st = m['runtime_profile']['stage_seconds']; fac = m.get('compressed_factors') or []
print(json.dumps(dict(case=case, mode=mode, rep=rep, arm=arm, force=bool(os.environ.get('FORCE')), threads=threads, nolib=bool(os.environ.get('NOLIB')), radial=used, regular=None if regular is None else dict(regular),
                      wall=wall, process=time.perf_counter()-t_proc, cpu=sum(resource.getrusage(resource.RUSAGE_SELF)[:2]), peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, stages=st,
                      backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], passed=bool(m['quality_gate']['passed']), digest=hashlib.sha256(F.tobytes()).hexdigest(), seeds=len(seeds),
                      ranks=[f['compressed'].get('max_rank') for f in fac], coefficients=[f['compressed'].get('geometry_coefficients') for f in fac], batches=batches, cap=cap, ghz=ghz)))
