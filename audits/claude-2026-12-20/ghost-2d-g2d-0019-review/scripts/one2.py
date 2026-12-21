"""One fresh-process solve. usage: one.py TREE MYSRC CASE MODE REP OUTDIR
CASE: a name from big.SPEC, or cloud:<name> for a cases.SPECS entry. MODE: time | capture (save delivered solution batches) | direct (dense, direct RHS; audits captured batches found in OUTDIR)"""
import sys, json, time, resource, hashlib, types, glob, os
t_proc = time.perf_counter()
tree, mysrc, case, mode, rep, out = sys.argv[1:]; rep = int(rep)
sys.path.insert(0, tree); sys.path.insert(0, mysrc)
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.twod.assembly.native import near
from ghost_backend.compressed import hmatrix
from ghost_backend.linalg import sweep
kw = {}
if case.startswith('cloud:'):
    import cases; scene, folder, units, ghz, cap, deg = cases.make(tree, case[6:]); kw = dict(material_base_dir=folder)
else:
    import big; ghz, cap = big.SPEC[case]; scene = build_geometry_snapshot(*parse_geometry(big.text(case))); units = 'meters'; deg = 1
seeds = []
def draw(bits): seeds.append(7300100+100*rep+len(seeds)); return seeds[-1]
hmatrix.secrets = types.SimpleNamespace(randbits=draw)
calls = {}
for a in ('p1_fixed', 'p1_touching'):
    if hasattr(near, a) and mode != 'time':
        def w(*x, _f=getattr(near, a), _a=a, **k):
            r = _f(*x, **k)
            if r is not None: calls[_a] = calls.get(_a, 0)+1
            return r
        setattr(near, a, w)
opt = dict(automatic_options(cap), assembly_threads=1, blas_threads=1, basis_order=deg, mesh_strategy='global', angle_batch_size=256)
tag = case.replace(':', '_'); batches = []
if mode == 'direct':
    opt = dict(automatic_options(13.), assembly_threads=4, blas_threads=4, basis_order=deg, mesh_strategy='global', angle_batch_size=256, factorization='dense', rhs_compression='off', dense_residual_storage='memory')
if mode in ('capture', 'direct'):
    osolve = sweep.solve
    def hook(fac, rhs, *a, **k):
        i = len(batches); x = osolve(fac, rhs, *a, **k); row = dict(shape=list(rhs.shape), b=hashlib.sha256(np.asarray(rhs).tobytes()).hexdigest())
        if mode == 'capture': np.save('%s/x-%s-%s-%d.npy' % (out, tag, os.path.basename(tree), i), x)
        else:
            for f in sorted(glob.glob('%s/x-%s-*-%d.npy' % (out, tag, i))):
                c = np.load(f); p, e = fac.backward_errors_by_column(c, rhs, rhs-fac.a@c)
                row[os.path.basename(f).split('-')[-2]] = [float(p.max()), float(e.max()), int((p > 1e-12).sum()), int((e > 1e-12).sum())]
                d = c-x; fix = osolve(fac, rhs-fac.a@c, *a, **k); nx = np.linalg.norm(x, axis=0); rel = np.linalg.norm(d, axis=0)/nx; row[os.path.basename(f).split("-")[-2]+"_coef"] = [float(rel.max()), float(np.median(rel)), float((np.linalg.norm(d+fix, axis=0)/np.linalg.norm(d, axis=0)).max()), float(e.max()), float(np.linalg.norm(x, axis=0).max())]
        batches.append(row); return x
    sweep.solve = hook
t = time.perf_counter()
with execution_scope(opt, limit_blas=mode != 'direct'), compact_samples():
    r = solve_monostatic_rcs_2d(scene, [ghz], list(range(361)), geometry_units=units, strict_quality_gate=mode != 'direct', compute_condition_number=True, **kw)
wall = time.perf_counter()-t; m = r['metadata']
F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(361, 2)
if mode != 'time': np.save('%s/f-%s-%s-%s.npy' % (out, tag, os.path.basename(tree), mode), F)
st = m['runtime_profile']['stage_seconds']; fac = m.get('compressed_factors') or []
print(json.dumps(dict(case=case, mode=mode, rep=rep, tree=os.path.basename(tree), wall=wall, process=time.perf_counter()-t_proc, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, stages=st,
                      backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], passed=bool(m['quality_gate']['passed']), digest=hashlib.sha256(F.tobytes()).hexdigest(), calls=calls, seeds=seeds,
                      ranks=[f['compressed'].get('max_rank') for f in fac], coefficients=[f['compressed'].get('geometry_coefficients') for f in fac], batches=batches, cap=cap, ghz=ghz)))
