"""Which primitives the adaptive mesh refines: the choice must not depend on the rounding of a solver."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.adaptivity import MARKING_TIE, Indicators
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified


def marked(**scores):
    indicators = Indicators()
    indicators.scores = scores
    return indicators.marked()


class MarkingTests(unittest.TestCase):
    def test_sixty_percent_of_the_sum(self):
        self.assertEqual(marked(a=1., b=5., c=2., d=2.5), ['b', 'd'])
        self.assertEqual(marked(a=1., b=9.), ['b'])
        self.assertEqual(marked(a=0., b=3.), ['b'])
        self.assertEqual(marked(a=0., b=0.), [])
        self.assertEqual(marked(), [])

    def test_mirror_images_go_together(self):
        # The nose and one of the two sides have 60 percent.
        for noise in (0., 1e-14, -1e-14, 1e-6, -1e-6):
            with self.subTest(noise=noise):
                self.assertEqual(set(marked(nose=4., left=2., right=2.*(1+noise), end=1.)), {'nose', 'left', 'right'})
        self.assertEqual(marked(nose=4., left=2., right=2.*(1-2*MARKING_TIE), end=1.), ['nose', 'left'])

    def test_equal_scores_all_go_together(self):
        self.assertEqual(len(marked(**{'side%d' % i: 1+1e-13*(i % 3) for i in range(12)})), 12)


class SolverTests(unittest.TestCase):
    SQUARE = [(-.5, -.5), (-.5, .5), (.5, .5), (.5, -.5)]
    ANGLES = np.arange(0., 360., 5.)

    def solve(self, factorization):
        lines = ['Title: metal square', 'Segment: metal 2', 'properties: 2 -20 0 0 0']
        lines += ['{} {} {} {}'.format(*a, *b) for a, b in zip(self.SQUARE, self.SQUARE[1:]+self.SQUARE[:1])]
        snapshot = build_geometry_snapshot(*parse_geometry('\n'.join(lines+['IBCS_Resistances:', 'Dielectrics:', ''])))
        choices, choose = [], Indicators.marked

        def recorded(indicators):
            choices.append(set(choose(indicators)))
            return choose(indicators)
        options = dict(factorization=factorization, assembly_threads=1, blas_threads=1, mesh_strategy='adaptive')
        with patch.object(Indicators, 'marked', recorded), patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='1'), \
                execution_scope(options, limit_blas=True):
            result = solve_monostatic_rcs_2d_certified(snapshot, [4.], self.ANGLES.tolist(), geometry_units='meters', material_base_dir='.')
        fields = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
        return fields, choices, len(result['metadata']['adaptive_mesh']['steps'])

    def test_solvers_refine_the_same_panels_of_a_symmetric_body(self):
        dense, panels, steps = self.solve('dense')
        self.assertEqual(steps, 3)      # the third mesh is the one with marked primitives
        self.assertEqual({len(p) for p in panels}, {0, 4})      # none after the quadratic mesh, which has no scores
        peak = abs(dense).max()
        mirrored = dense[:, -np.arange(len(self.ANGLES)) % len(self.ANGLES)]
        self.assertLess(abs(dense-mirrored).max(), 1e-10*peak)
        compressed, others, _ = self.solve('compressed')
        self.assertEqual(panels, others)
        self.assertLess(abs(compressed-dense).max(), 1e-9*peak)


if __name__ == '__main__':
    unittest.main()
