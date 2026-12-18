"""Where one frequency spends its time (cProfile, one process, one thread). usage: prof.py GHOST_ROOT GEO FREQ UNITS OUT.txt [method=dense|compressed] [ppw=N] [nang=361] [mesh_reference=GHz]"""
import cProfile, pstats, io, os, sys
import numpy as np
root, geo, freq, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
nang = int(kw.get('nang', 361)); ang = np.linspace(0., 360., nang).tolist()
options = dict(factorization=kw.get('method', 'dense'), basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1, angle_batch_size=256, rhs_compression='auto')
extra = dict(mesh_reference_ghz=float(kw['mesh_reference'])) if 'mesh_reference' in kw else {}
pr = cProfile.Profile()
with execution_scope(options, limit_blas=True), compact_samples():
    pr.enable(); r = solve_monostatic_rcs_2d(snapshot, [float(freq)], ang, material_base_dir=directory, geometry_units=units, strict_quality_gate=False, **extra); pr.disable()
md = r['metadata']; st = pstats.Stats(pr); total = st.total_tt
rows = []
for (fn, line, name), (cc, nc, tt, ct, callers) in st.stats.items(): rows.append((tt, ct, nc, os.path.basename(fn), line, name))
rows.sort(reverse=True)
def share(pred): return sum(r_[0] for r_ in rows if pred(r_))/total
groups = dict(
    special_functions=share(lambda r_: any(s in r_[5].lower() for s in ('hankel', 'jv', 'yv', 'bessel', 'h0', 'h1', 'kv')) or r_[3] in ('special.py',) or 'ufunc' in r_[5] and 'special' in r_[5]),
    lapack_blas=share(lambda r_: any(s in r_[5].lower() for s in ('getrf', 'getrs', 'gemm', 'lu_factor', 'lu_solve', 'trsm', 'qr', 'svd', 'solve_triangular', 'matmul', ' dot', 'einsum'))),
    geometry_mesh=share(lambda r_: r_[3] in ('geometry.py', 'meshing.py', 'curves.py', 'basis.py', 'adaptive_geometry.py', 'spatial.py', 'regions.py', 'validation.py', 'quality.py', 'preparation.py')))
with open(out, 'w') as fh:
    fh.write('unknowns %s backend %s profiled seconds %.2f\n' % (md.get('dense_largest_system'), md.get('linear_backend'), total))
    fh.write('stage seconds %s\n' % {k: round(v, 3) for k, v in sorted((md.get('runtime_profile') or {}).get('stage_seconds', {}).items(), key=lambda kv: -kv[1])})
    fh.write('own-time shares: %s\n' % {k: round(v, 4) for k, v in groups.items()})
    for tt, ct, nc, fn, line, name in rows[:45]: fh.write('%8.3f %8.3f %9d %s:%d %s\n' % (tt, ct, nc, fn, line, name[:70]))
print(open(out).read()[:3500])
