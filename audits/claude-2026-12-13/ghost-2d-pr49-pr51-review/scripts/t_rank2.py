"""Forced compression on axis-aligned bodies: cause of the inverse rank rejection.
usage: t_rank2.py ROOT CASE N [rot=deg] [order=tie] [backend=compressed] [save=file.npz] [cmp=file.npz]
CASE: bridge | rect (one dielectric rectangle, no card) | bodies (the bridge's two solids, no card)"""
import sys, math, time, warnings, numpy as np
root, case, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); kw = dict(a.split('=') for a in sys.argv[4:])
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
import ghost_backend.linalg.hierarchical as hf
import os; ex = os.environ.get('EX') or root + '/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo'
if case == 'rect':
    from scene import ghost_text
    text = ghost_text([(-.12, -.045, -.022, .032, 3.4-.08j, 1+0j)], [], 0., n=n)
else:
    text = open(ex, encoding='utf-8').read().replace('3 16 0 ', '3 %d 0 ' % n).replace('1 32 10 ', '1 %d 10 ' % (2*n))
    if case == 'bodies':
        L = text.splitlines(); i = next(k for k, l in enumerate(L) if l.strip().lower().startswith('segment') and l.split()[-1] == '1')
        j = next(k for k in range(i + 1, len(L)) if not L[k].strip() or L[k].strip()[0].isalpha() and not L[k].lower().startswith('properties'))
        text = '\n'.join(L[:i] + L[j:])
if 'rot' in kw:
    a = math.radians(float(kw['rot'])); c, s = math.cos(a), math.sin(a); out = []
    for l in text.splitlines():
        p = l.split()
        try: v = [float(x) for x in p]; ok = len(v) == 4
        except ValueError: ok = False
        out.append('%.15g %.15g %.15g %.15g' % (c*v[0]-s*v[1], s*v[0]+c*v[1], c*v[2]-s*v[3], s*v[2]+c*v[3]) if ok else l)
    text = '\n'.join(out)
if kw.get('order') == 'tie':
    def spatial_order(coordinates, ids, leaf=128):
        """In-memory experiment only: break exact ties on the split axis by the other coordinate."""
        if len(ids) <= leaf: return ids
        axis = int(np.argmax(np.ptp(coordinates[ids], axis=0)))
        ids = ids[np.lexsort((coordinates[ids, 1-axis], coordinates[ids, axis]))]
        mid = len(ids)//2
        return np.r_[spatial_order(coordinates, ids[:mid], leaf), spatial_order(coordinates, ids[mid:], leaf)]
    import ghost_backend.compressed.hmatrix as h1, ghost_backend.compressed.operator as h2
    hf.spatial_order = h1.spatial_order = h2.spatial_order = spatial_order
rot = float(kw.get('rot', 0)); ang = [a + rot for a in (7., 46., 84., 171., 217.)]
t = time.perf_counter(); label = '%s N=%d %s' % (case, n, ' '.join(sys.argv[4:]))
try:
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        with execution_scope(dict(factorization=kw.get('backend', 'compressed'), basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1), limit_blas=True):
            r = solver.solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [1.], ang, geometry_units='meters', compute_condition_number=True)
    m = r['metadata']; A = {p: np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['co_solved_samples'][p]]) for p in ('VV', 'HH')}
    extra = ''
    if 'save' in kw: np.savez(kw['save'], **A)
    if 'cmp' in kw:
        z = np.load(kw['cmp']); extra = ' | vs %s: VV %.1e HH %.1e' % (kw['cmp'].split('/')[-1], *(np.max(abs(A[p]-z[p]))/np.max(abs(z[p])) for p in ('VV', 'HH')))
    print('%-46s SOLVED unknowns %s backend %s cond %.2e resid %.1e %.0fs%s %s' % (label, m.get('dense_largest_system'), m.get('linear_backend'), m.get('condition_est_max') or 0, m.get('residual_norm_max') or 0, time.perf_counter()-t, extra,
          [str(x.message)[:70] for x in w if 'GHOST' in str(x.message)]), flush=True)
except Exception as exc:
    print('%-46s FAILED %s: %s (%.0fs)' % (label, type(exc).__name__, str(exc)[:75], time.perf_counter()-t), flush=True)
