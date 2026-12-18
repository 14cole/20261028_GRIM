"""Research prototypes on dense matrices of ONE fixed mesh (nothing here is product code):
  (1) previous-frequency LU reused for the next frequency: stationary refinement and right-preconditioned GMRES, iterations against the step
  (2) entry-wise polynomial interpolation of the matrix in frequency: error against band width and node count
usage: pre.py GHOST_ROOT GEO UNITS OUT.json f0=<GHz> [ppw=N] [steps=0.001,0.003,0.01,0.03,0.1] [bands=0.02,0.05,0.1,0.2] [nodes=3,5,7] [nang=9] [inches=1]"""
import json, os, sys, time, re
import numpy as np
import scipy.linalg as la
from scipy.sparse.linalg import gmres, LinearOperator
root, geo, units, out = sys.argv[1:5]; kw = dict(a.split('=', 1) for a in sys.argv[5:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg import sweep
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
f0 = float(kw['f0']); steps = [float(x) for x in kw.get('steps', '0.001,0.003,0.01,0.03,0.1').split(',')]; bands = [float(x) for x in kw.get('bands', '0.02,0.05,0.1,0.2').split(',')]
nodes = [int(x) for x in kw.get('nodes', '3,5,7').split(',')]; top = f0*(1+max(steps+bands)); nang = int(kw.get('nang', 9)); ang = np.linspace(0., 360., nang, endpoint=False).tolist()
pts = np.array([[float(v) for v in l.split()] for l in open(geo) if re.fullmatch(r'\s*(-?[\d.eE+-]+\s+){3}-?[\d.eE+-]+\s*', l)]).reshape(-1, 2)*(0.0254 if units == 'inches' else 1.)
extent = float(np.linalg.norm(pts.max(axis=0)-pts.min(axis=0))); kD = 2*np.pi*f0*1e9/299792458.*extent
options = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1, angle_batch_size=256, rhs_compression='off', dense_residual_storage='memory')
orig = sweep.solve; grabbed = []
def hook(factor, rhs, *a, **k):
    x = orig(factor, rhs, *a, **k); grabbed.append((np.array(np.asarray(factor.a), copy=True), np.array(rhs, copy=True), np.array(x, copy=True))); return x
sweep.solve = hook; cache = {}
def system(f):
    f = round(float(f), 9)
    if f not in cache:
        grabbed.clear(); t = time.perf_counter()
        with execution_scope(options, limit_blas=True), compact_samples():
            solve_monostatic_rcs_2d(snapshot, [f], ang, material_base_dir=directory, geometry_units=units, strict_quality_gate=False, mesh_reference_ghz=top)
        cache[f] = (grabbed[0], time.perf_counter()-t)          # first polarisation only (largest work is identical for the second)
    return cache[f][0]
rep = dict(geo=os.path.basename(geo), f0=f0, extent_m=extent, k0_extent=kD, extent_wavelengths=kD/(2*np.pi), kw=kw)
A0, B0, X0 = system(f0); n = len(A0); rep['unknowns'] = n; rep['solve_seconds_product'] = cache[round(f0, 9)][1]
t = time.perf_counter(); lu0 = la.lu_factor(A0); rep['lu_seconds'] = time.perf_counter()-t
t = time.perf_counter(); la.lu_solve(lu0, B0); rep['lu_solve_seconds_all_rhs'] = time.perf_counter()-t; rep['rhs_columns'] = int(B0.shape[1])
t = time.perf_counter(); A0@X0; rep['matvec_seconds_all_rhs'] = time.perf_counter()-t
reuse = []
for s in steps:
    A, B, X = system(f0*(1+s)); assert len(A) == n
    # stationary refinement with the stale factor (block, all right-hand sides at once)
    x = la.lu_solve(lu0, B); it = 0; hist = []
    bn = np.linalg.norm(B, axis=0)
    while it < 60:
        r = B-A@x; e = float(np.max(np.linalg.norm(r, axis=0)/bn)); hist.append(e)
        if e < 1e-12 or (it > 4 and e > hist[0]*10) or not np.isfinite(e): break
        x += la.lu_solve(lu0, r); it += 1
    stationary = dict(iterations=it, converged=bool(hist[-1] < 1e-12), first=hist[0], last=hist[-1], error_vs_direct=float(np.max(np.linalg.norm(x-X, axis=0)/np.linalg.norm(X, axis=0))) if hist[-1] < 1e-12 else None)
    its = []; t = time.perf_counter()
    for c in range(min(4, B.shape[1])):
        cnt = [0]
        def cb(_): cnt[0] += 1
        M = LinearOperator((n, n), matvec=lambda v: la.lu_solve(lu0, v), dtype=complex)
        y, info = gmres(A, B[:, c], M=M, rtol=1e-12, atol=0., restart=300, maxiter=2, callback=cb, callback_type='pr_norm')
        its.append(dict(iterations=cnt[0], info=int(info), error=float(np.linalg.norm(y-X[:, c])/np.linalg.norm(X[:, c]))))
    tg = (time.perf_counter()-t)/len(its)
    d = la.lu_solve(lu0, A)-np.eye(n)
    reuse.append(dict(step=s, delta_k_extent=kD*s, stationary=stationary, gmres=its, gmres_seconds_per_rhs=tg, norm_I_minus_M_A_fro=float(np.linalg.norm(d)), spectral_radius=float(np.max(abs(np.linalg.eigvals(d)))) if n <= 3600 else None))
    print('reuse', s, json.dumps(reuse[-1])[:400], flush=True)
rep['lu_reuse'] = reuse
interp = []
for w in bands:
    a, b = f0, f0*(1+w); tests = [a+(b-a)*q for q in (0.21, 0.5, 0.83)]
    for m in nodes:
        fn = [(a+b)/2+(b-a)/2*np.cos((2*i+1)*np.pi/(2*m)) for i in range(m)]; mats = [system(f)[0] for f in fn]; worst = dict(matrix=0., solution=0.)
        for ft in tests:
            At, Bt, Xt = system(ft); Ai = np.zeros_like(At)
            for i in range(m):
                l = 1.
                for j in range(m):
                    if j != i: l *= (ft-fn[j])/(fn[i]-fn[j])
                Ai += l*mats[i]
            worst['matrix'] = max(worst['matrix'], float(np.linalg.norm(Ai-At)/np.linalg.norm(At)))
            xi = la.solve(Ai, Bt); worst['solution'] = max(worst['solution'], float(np.max(np.linalg.norm(xi-Xt, axis=0)/np.linalg.norm(Xt, axis=0))))
        interp.append(dict(band=w, nodes=m, band_k_extent=kD*w, **worst)); print('interp', json.dumps(interp[-1]), flush=True)
    for f in list(cache):
        if f != round(f0, 9) and not any(abs(f-round(f0*(1+s), 9)) < 1e-12 for s in steps): del cache[f]
rep['matrix_interpolation'] = interp; rep['assemblies'] = None
json.dump(rep, open(out, 'w'), indent=1)
