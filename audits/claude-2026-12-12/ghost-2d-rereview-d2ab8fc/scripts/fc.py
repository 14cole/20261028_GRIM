"""Memory forecast vs measured peak. usage: fc.py ROOT GEO FREQ UNITS METHOD"""
import sys, os, json, resource
import numpy as np
root, geo, freq, units, method = sys.argv[1:6]
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
loaded = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
opts = dict(basis_order=1, mesh_strategy='global', factorization=method, assembly_threads=1, blas_threads=1)
with execution_scope(opts, limit_blas=True):
    r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0, 360, 5.).tolist(), material_base_dir=directory, geometry_units=units)
peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o[:2]): yield from walk(v, path + '/%d' % i)
    elif isinstance(o, (int, float)) and any(w in path.lower() for w in ('forecast', 'peak', 'memory', 'budget', 'bytes')) and o > 2**20:
        yield path, o
print(json.dumps(dict(geo=os.path.basename(geo), freq=freq, method=method, import_mib=round(loaded), peak_mib=round(peak))))
for p, v in walk(r['metadata']): print('  %-110s %10.0f MiB' % (p[-110:], v/2**20))
