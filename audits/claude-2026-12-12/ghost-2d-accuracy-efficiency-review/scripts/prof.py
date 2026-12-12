"""Profile one compressed solve (single thread). usage: prof.py ROOT GEO FREQ UNITS [eta]"""
import sys, os, cProfile, pstats, time, resource, io, json
import numpy as np
root, geo, freq, units = sys.argv[1:5]
os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root)
from ghost_backend.compressed import hmatrix as hm
if len(sys.argv) > 5: hm.ETA = float(sys.argv[5])
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
opts = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1)
pr = cProfile.Profile(); t = time.perf_counter()
with execution_scope(opts, limit_blas=True):
    pr.enable()
    r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0, 360, 5.).tolist(), material_base_dir=directory, geometry_units=units)
    pr.disable()
print('ROOT', root, 'eta', hm.ETA, 'seconds', round(time.perf_counter()-t, 1), 'peakMiB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
st = r['metadata']['runtime_profile']['stage_seconds']; print(json.dumps({k: round(v, 1) for k, v in st.items() if v > 1}))
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats('tottime').print_stats(22); print(s.getvalue()[:6000])
a = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in r['samples']]); np.save(sys.argv[6] if len(sys.argv) > 6 else '/dev/null', a)
