"""How many corrections in double precision a factorization in single precision needs, on GHOST's own matrices.

    python studies/gpu/corrections.py kite:3 duct:4:3        # NAME:GHZ, or NAME:GHZ:DEGREE (2 by default)
"""
import os
from pathlib import Path
import sys
from unittest.mock import patch
import warnings

import numpy as np
import scipy.linalg as la

ROOT = Path(__file__).resolve().parents[2]


def backward_errors(matrix, rhs, scaling, count=5):
    """The largest backward error of the balanced system after 0, 1, ... corrections, for up to 48 angles."""
    rows, columns, norm = scaling
    a, b = matrix/rows[:, None]/columns, rhs[:, :48]/rows[:, None]
    factor = la.lu_factor(np.array(a, np.complex64, order='F'), overwrite_a=True, check_finite=False)
    x, residual, found = np.zeros_like(b), b, []
    for _ in range(count):
        x = x+la.lu_solve(factor, residual.astype(np.complex64), check_finite=False)
        residual = b-a @ x
        found.append((abs(residual).sum(0)/(norm*abs(x).sum(0)+abs(b).sum(0))).max())
    return found


def systems(body):
    """(unknowns, condition number, backward errors) of both polarizations of one mesh."""
    from compare import geometry
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.linalg import dense
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.twod import solver
    name, frequency, *degree = body.split(':')
    snapshot, folder, units = geometry(name)
    found, solve, degree = {}, dense.DenseFactor.solve, int(degree[0]) if degree else 2

    def observed(self, rhs):
        if id(self) not in found and np.ndim(rhs) == 2 and np.shape(rhs)[1] > 8:
            found[id(self)] = len(self.a), self.condition, backward_errors(self.a, np.asarray(rhs, complex), self._condition_scaling)
        return solve(self, rhs)
    options = dict(factorization='dense', basis_order=degree, mesh_strategy='global', dense_residual_storage='memory')
    with patch.object(dense.DenseFactor, 'solve', observed), patch.dict(os.environ, GHOST_2D_MIRROR_LU='0'), \
            execution_scope(options, limit_blas=True), warnings.catch_warnings():
        warnings.simplefilter('ignore')
        solver.solve_monostatic_rcs_2d(specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=20 if degree == 1 else 7)),
                                       [float(frequency)], np.arange(0., 360., 5.).tolist(), material_base_dir=folder,
                                       geometry_units=units, compute_condition_number=True)
    return list(found.values())


if __name__ == '__main__':
    sys.path[:0] = [str(ROOT), str(ROOT/'studies/fmm'), str(ROOT/'studies/corner_grading')]
    for body in sys.argv[1:]:
        for unknowns, condition, errors in systems(body):
            print('| {} | {:,d} | {:.0e} | {} |'.format(body, unknowns, condition, ' | '.join('{:.0e}'.format(e) for e in errors)), flush=True)
