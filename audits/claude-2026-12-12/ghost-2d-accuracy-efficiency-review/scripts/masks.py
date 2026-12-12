"""Does separation grouping trigger, and how much does it change the solution? Compare grouping on vs off (dev)."""
import sys, os, json, time
import numpy as np
root, geo, freq, units, degree = sys.argv[1:6]
os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root)
from ghost_backend.twod import operators as op
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
snapshot, directory = load_geometry_snapshot(geo, {})
orig = op._far_order_masks; stats = dict(tiles=0, split=0, pairs=0, lowered=0)
def counting(active, ratio, minimum, order, order_at):
    groups = list(orig(active, ratio, minimum, order, order_at))
    stats['tiles'] += 1; stats['split'] += len(groups) > 1; stats['pairs'] += int(active.sum())
    stats['lowered'] += sum(int(m.sum()) for q, m in groups if q < order)
    return groups
def single(active, ratio, minimum, order, order_at):
    return [(order, active)]
def run(fn):
    op._far_order_masks = fn
    opts = dict(basis_order=int(degree), mesh_strategy='global', factorization='dense', assembly_threads=1, blas_threads=1)
    t = time.perf_counter()
    with execution_scope(opts, limit_blas=True):
        r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0, 360, 5.).tolist(), material_base_dir=directory, geometry_units=units)
    t = time.perf_counter() - t
    s = r['samples']; pol = np.array([x['polarization'] for x in s])
    return pol, np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]), t, r['metadata']['runtime_profile']['stage_seconds'].get('assembly')
pol, a, ta, asa = run(counting); _, b, tb, asb = run(single)
print(json.dumps(dict(geo=geo.split('/')[-1], freq=freq, degree=degree, **stats,
      diff={p: float(np.abs(a[pol == p]-b[pol == p]).max()/np.abs(b[pol == p]).max()) for p in ('VV', 'HH')},
      seconds_grouped=round(ta, 2), seconds_single=round(tb, 2), assembly_grouped=asa, assembly_single=asb)))
