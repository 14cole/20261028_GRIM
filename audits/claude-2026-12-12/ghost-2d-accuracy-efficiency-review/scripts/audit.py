"""Full-row audit of a compressed solve on any geometry, reusing the branch's audit logic.
usage: audit.py ROOT GEO FREQ UNITS [degree] [ppw]"""
import sys, json
root, geo, freq, units = sys.argv[1:5]
degree = int(sys.argv[5]) if len(sys.argv) > 5 else 1
sys.path.insert(0, root)
import scripts.benchmark_twod_asymmetric as b
from ghost_backend.runs.inputs import load_geometry_snapshot
def geometry(case):
    snapshot, directory = load_geometry_snapshot(geo, {})
    if len(sys.argv) > 6:
        from ghost_backend.runs.controls import specified_mesh_snapshot
        snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(sys.argv[6])))
    return snapshot, directory, float(freq), units
b.geometry = geometry
try:
    r = b.audit('x', 1, degree)
    worst = max(max(c['physical'], c['equilibrated']) for c in r['checks'])
    sol = max(c['relative_solution_l2'] for c in r['checks'])
    print(json.dumps(dict(geo=geo.split('/')[-1], freq=freq, degree=degree, dofs=r['dofs'], full_row_backward_error=worst, solution_l2=sol, field=r['relative_peak_error'])))
except Exception as e:
    print(json.dumps(dict(geo=geo.split('/')[-1], freq=freq, degree=degree, error='%s: %s' % (type(e).__name__, e))))
