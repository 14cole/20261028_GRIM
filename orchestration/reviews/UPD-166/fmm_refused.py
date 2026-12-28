"""How far over its limit is the FMM's own check in normal Automatic runs of a free-standing tapered card, and what does the refusal cost?
    fmm_refused.py CHECKOUT GHZ[,GHZ] [go-on|stop] [NAME] [MESH] [ORDER]
go-on: the check is repeated with a limit ten times as wide, so the FMM is used although its check refuses it. stop: the run ends at the first refusal."""
import os, resource, sys, time, warnings
from pathlib import Path
tree, many = Path(sys.argv[1]), [float(each) for each in sys.argv[2].split(',')]
how = sys.argv[3] if len(sys.argv) > 3 else 'go-on'
name = sys.argv[4] if len(sys.argv) > 4 else 'tapered card'
mesh = sys.argv[5] if len(sys.argv) > 5 else 'adaptive'
order = int(sys.argv[6]) if len(sys.argv) > 6 else 1
sys.path[:0] = [str(tree / 'tools/GHOST/tests'), str(tree / 'tools/GHOST')]
os.chdir(tree / 'tools/GHOST')
import numpy as np
import test_twod_fmm as t
from ghost_backend.execution.options import execution_scope
from ghost_backend.fmm import integrity
from ghost_backend.twod import solver
compare = integrity.compare
SUM, SQUARE = integrity.SUM_LIMIT, integrity.SQUARE_LIMIT


class Stopped(BaseException):
    pass


def told(*args, **kwargs):
    began = time.time()
    try:
        found = compare(*args, **kwargs)
        print(f'   taken: {str(found)[:200]} ({time.time() - began:.1f} s)', flush=True)
        return found
    except Exception as problem:
        print(f'   REFUSED: {str(problem)[:230]}', flush=True)
        if how == 'stop':
            raise Stopped from None
        integrity.SUM_LIMIT, integrity.SQUARE_LIMIT = 10 * SUM, 10 * SQUARE
        try:
            return compare(*args, **kwargs)
        finally:
            integrity.SUM_LIMIT, integrity.SQUARE_LIMIT = SUM, SQUARE


integrity.compare = told
for module in list(sys.modules.values()):
    if getattr(module, '__name__', '').startswith('ghost_backend.fmm') and getattr(module, 'compare', None) is compare:
        module.compare = told
for ghz in many:
    began = time.time()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        try:
            with execution_scope(dict(mesh_strategy=mesh, factorization='adaptive', basis_order=order, assembly_threads=4, blas_threads=4)):
                result = solver.solve_monostatic_rcs_2d(t.geometry(name), [ghz], np.arange(0., 181., 5.).tolist(), geometry_units='meters', material_base_dir=str(t.ROOT))
        except Stopped:
            print(f'{name} {ghz:g} GHz: stopped after {time.time() - began:.0f} s', flush=True)
            continue
    meta = result['metadata']
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    print(f"{name} {ghz:g} GHz {mesh} P{order}: {time.time() - began:.0f} s, peak {peak:.1f} GB, backend {meta.get('linear_backend')}, method {meta.get('solver_method')}", flush=True)
    keep = os.environ.get('KEEP')
    if keep:
        np.savez(f'{keep}_{ghz:g}.npz', **{pol: np.array([[row['rcs_linear'], row.get('rcs_amp_phase_deg', 0.) or 0.] for row in rows], float) for pol, rows in result.get('co_solved_samples', {}).items()})
    for each in caught:
        if 'FMM' in str(each.message) or 'hierarchical' in str(each.message).lower():
            print('   WARNING', str(each.message)[:300], flush=True)
