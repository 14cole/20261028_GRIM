"""Sides with equal scores in the adaptive refinement: what does it change to refine all of them instead of some?

    python studies/corner_grading/ties.py [SHAPE ...] [--frequencies 4] [--fmm]       # every shape of corners.py: about 4 minutes

Every shape is solved as GHOST's window does it, once with the rule from before (``some``: sides are taken by their score until they
have 60 % of the sum, so rounding decides between equal ones) and once with the present one (``all``: sides that tie with the last one
are taken too). Printed for both: the unknowns, the largest error of the complex field over the peak, against cubic elements on a finer
mesh, and how far Compressed (``--fmm``: with the fast multipole method) is from Dense. Four processes, no application code changes.
The dielectric shapes need more than 16 GB together at 8 GHz.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import os
from unittest.mock import patch

import corners
import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod import adaptivity
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified

ANGLES = np.arange(0., 360., 5.)


def certified(shape, frequency, factorization, tie):
    options = dict(factorization=factorization, assembly_threads=1, blas_threads=1, mesh_strategy='adaptive')
    with patch.object(adaptivity, 'MARKING_TIE', tie), patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='1'), execution_scope(options, limit_blas=True):
        result = solve_monostatic_rcs_2d_certified(corners.load(shape)[0], [frequency], ANGLES.tolist(), geometry_units='meters', material_base_dir='.')
    fields = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
    return fields, result['metadata']['dense_largest_system']


def difference(a, b):
    return float((abs(a-b).max(1)/abs(b).max(1)).max())


def study(job):
    shape, frequency, fmm = job
    os.environ['GHOST_2D_FMM'] = str(int(fmm))
    line = '{:13s} {:g} GHz'.format(shape, frequency)
    try:
        with patch.object(corners, 'ANGLES', ANGLES):
            true = corners.solve(shape, frequency, 3, 8., 'deep')[0].T
    except NotImplementedError:
        true = None
    results = []
    for name, tie in (('some', -1.), ('all', adaptivity.MARKING_TIE)):      # -1: nothing counts as equal
        try:
            dense, unknowns = certified(shape, frequency, 'dense', tie)
            compressed, _ = certified(shape, frequency, 'compressed', tie)
        except ValueError as refused:
            return line+'  refused: '+str(refused)[:90]
        results.append(dense)
        line += ' | {:4s} {:5d} unknowns, error {:.1e}, other solver {:.0e}'.format(
            name, unknowns, difference(dense, true) if true is not None else np.nan, difference(compressed, dense))
    return line+(' | the same' if np.array_equal(*results) else '')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('shapes', nargs='*', default=list(corners.SHAPES))
    p.add_argument('--frequencies', type=float, nargs='+', default=[4.], help='GHz; the shapes are about 1 m wide')
    p.add_argument('--fmm', action='store_true')
    a = p.parse_args()
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(study, [(s, f, a.fmm) for f in a.frequencies for s in a.shapes]):
            print(line, flush=True)


if __name__ == '__main__':
    main()
