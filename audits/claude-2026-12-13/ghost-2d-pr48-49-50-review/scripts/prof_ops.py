"""Where the mixed sheet/dielectric coefficient time goes: separate S, K, K', W passes vs a fused pass.
usage: prof_ops.py ROOT M FREQ_GHZ"""
import sys, time, numpy as np
root, m, f = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path.insert(0, root)
import mkscene
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver as rcs
from ghost_backend.compressed.coefficients import NativeOracle
import ghost_backend.compressed.coefficients as co
opts = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1)
calls = []
orig = NativeOracle._primitive
def timed(self, kind, rows, cols, k, weights):
    t = time.perf_counter(); v = orig(self, kind, rows, cols, k, weights); calls.append((kind, complex(k), len(rows)*len(cols), time.perf_counter() - t)); return v
NativeOracle._primitive = timed
with execution_scope(opts, limit_blas=True):
    t0 = time.perf_counter()
    res = rcs.solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(mkscene.text(m))), [f], [10., 100., 200.], geometry_units='meters', compute_condition_number=False)
    total = time.perf_counter() - t0
meta = res['metadata']; n = meta.get('dense_largest_system')
print('unknowns', n, 'total solve s %.2f' % total, 'stages', {k: round(v, 2) for k, v in (meta.get('runtime_profile') or {}).get('stage_seconds', {}).items()})
agg = {}
for kind, k, e, t in calls:
    key = (kind, 'k0' if abs(k.imag) < 1e-12 and abs(k - calls[0][1]) < 1e-9 else 'k_body'); a = agg.setdefault(key, [0, 0, 0.]); a[0] += 1; a[1] += e; a[2] += t
tot_t = sum(a[2] for a in agg.values()); tot_e = sum(a[1] for a in agg.values())
for key, a in sorted(agg.items()): print('  %-3s %-6s calls %-5d entries %.3e (%.2f N^2 per polarisation)  seconds %.2f (%.0f%%)' % (*key, a[0], a[1], a[1]/n**2/2, a[2], 100*a[2]/tot_t))
print('  primitive passes: %.2f s of %.2f s total; coefficient entries evaluated %.2f N^2 per polarisation for an N^2 system' % (tot_t, total, tot_e/n**2/2))
