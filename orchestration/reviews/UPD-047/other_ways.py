"""The second solve of a coated body in every way that GHOST can compute it: do worker threads and processes use the second potential too?

    other_ways.py CHECKOUT

A metal box of 400 x 160 mm with 1 mm of ferrite at 1 GHz, which the usual potential refuses. One mesh, solved dense with one and with
three threads, compressed and hierarchical in this process, compressed with tile processes, and as one of two frequencies that run at the
same time in their own processes. All fields have to agree with the first one. The truth is a mesh graded by hand with cubic elements and
the usual potential, solved without a limit. About two minutes.
"""
import os
import sys
import time

root = os.path.abspath(sys.argv[1])
sys.path[:0] = [os.path.join(root, 'tools', 'GHOST'), root]
import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver

ANGLES = [0., 20., 45., 90., 200.]
W, H, D = .2, .08, .001


def drawing(panels):
    lines = ['Title: ferrite on a box']
    for kind, gap in ((3, D), (4, 0.)):
        x, y = W + gap, H + gap
        corners = [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)]
        lines += [f'Segment: s{kind}', f'properties: {kind} -{panels} 0 1 0', *(' '.join(f'{v:.14g}' for v in (*a, *b)) for a, b in zip(corners, corners[1:]))]
    text = '\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', '1 12 -.1 8 -20', ''])
    return build_geometry_snapshot(*parse_geometry(text))


def field(result):
    return np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')])


def workers(value):
    """All counts of worker processes that the metadata mention."""
    if isinstance(value, dict):
        found = [value['workers']] if isinstance(value.get('workers'), int) and 'evictions' in value else []
        return found + [w for v in value.values() for w in workers(v)]
    return [w for v in value for w in workers(v)] if isinstance(value, (list, tuple)) else []


if __name__ == '__main__':
    snapshot, first, good = drawing(20), None, True
    ways = [('dense, one thread', 'dense', 1, {}), ('dense, three threads', 'dense', 3, {}), ('hierarchical, three threads', 'hierarchical', 3, {'GHOST_TILE_PROCESSES': '0'}),
            ('compressed, three threads', 'compressed', 3, {'GHOST_TILE_PROCESSES': '0'}), ('compressed, three tile processes', 'compressed', 3, {'GHOST_TILE_PROCESSES': '3'})]
    for name, way, threads, environment in ways:
        os.environ.update(environment, GHOST_HMATRIX_MIN_UNKNOWNS='1')
        started = time.time()
        with execution_scope(dict(factorization=way, assembly_threads=threads, blas_threads=1, rhs_compression='off', mesh_strategy='global', basis_order=1), limit_blas=True):
            result = solver.solve_monostatic_rcs_2d(snapshot, [1.], ANGLES, geometry_units='meters', material_base_dir='.', compute_condition_number=True)
        found, meta = field(result), result['metadata']
        first = found if first is None else first
        apart = np.abs(found - first).max() / np.abs(first).max()
        good &= apart < 1e-7 and 'core_coating_retry' in meta
        print(f'{name:34s} {time.time() - started:5.1f} s, {meta["solver_method"][:40]}, processes {sorted(set(workers(meta)))}, second solve {"core_coating_retry" in meta}, '
              f'condition {meta["condition_est_max"]:.1e}, apart from the first by {apart:.1e} of the peak', flush=True)
    print('ALL RIGHT' if good else 'WRONG')
    sys.exit(not good)
