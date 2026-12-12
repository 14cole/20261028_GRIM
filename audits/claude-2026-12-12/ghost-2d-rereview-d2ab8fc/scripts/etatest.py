"""Compressed solve with the admissibility parameter forced (wraps HMatrixOperator.__init__, because ETA is bound as a
default argument). usage: etatest.py ROOT GEO FREQ UNITS ETA OUT.npy"""
import sys, os, time, resource, json
import numpy as np
root, geo, freq, units, eta, out = sys.argv[1:7]
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.compressed import hmatrix as hm
init = hm.HMatrixOperator.__init__
def patched(self, *a, **k):
    k.setdefault('eta', float(eta)); return init(self, *a, **k)
hm.HMatrixOperator.__init__ = patched
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
opts = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1)
t = time.perf_counter()
with execution_scope(opts, limit_blas=True):
    r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0, 360, 5.).tolist(), material_base_dir=directory, geometry_units=units)
m = r['metadata']; st = m['runtime_profile']['stage_seconds']; c = m['compressed_factors'][0]['compressed']
print(json.dumps(dict(eta_requested=eta, eta_used=c.get('eta'), freq=freq, seconds=round(time.perf_counter()-t, 1),
      peak_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024), backend=m['linear_backend'],
      operators=round(st['operators']), assembly=round(st['hmatrix_assembly']), factorization=round(st['factorization']),
      max_rank=c['max_rank'], coef_M=round(c['geometry_coefficients']/1e6, 1), retained_mib=round(c['retained_bytes']/2**20),
      direct_svd_lists=c.get('direct_svd_lists'), row_error=c['sampled_row_error'])), flush=True)
s = r['samples']; np.save(out, np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]))
