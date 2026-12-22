import sys
tree, mysrc, kdir, case = sys.argv[1:]
sys.path.insert(0, tree); sys.path.insert(0, mysrc); sys.path.insert(0, kdir)
from ghost_backend.compressed import hmatrix as h
import layers
seen = []
old = h._fit_scales
def spy(t):
    lay = getattr(t.oracle, 'layout', None)
    seen.append((type(t.oracle).__name__, getattr(t.oracle, 'kind', None), None if lay is None else [(i['r_m'], i['r_p']) for i in lay['ifaces']], None if lay is None else bool(h._multiple_transmitting_interfaces(lay)), layers.nested(t) if lay is not None else None))
    return old(t)
h._fit_scales = spy
import shapes58 as big
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.execution.options import automatic_options, execution_scope
ghz, cap, deg = big.SPEC[case]; scene = build_geometry_snapshot(*parse_geometry(big.text(case)))
opt = dict(automatic_options(cap), assembly_threads=1, blas_threads=1, basis_order=deg, mesh_strategy='global', factorization='compressed', rhs_compression='auto')
with execution_scope(opt, limit_blas=True):
    solve_monostatic_rcs_2d(scene, list(ghz), [0, 90], geometry_units='meters')
print(seen)
