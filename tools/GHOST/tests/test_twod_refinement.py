"""When Dense corrects a solution with a second solve, and when that would change nothing that matters."""
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.linalg import dense
from ghost_backend.linalg.dense import DenseFactor, STRICT_TARGET, LOOSE_TARGET, SOLUTION_ERROR
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

KITE = ('Title: kite\nSegment: kite\nproperties: 2 -20 0 0 0\n0 0 .1 .15\n.1 .15 .35 0\n.35 0 .1 -.12\n.1 -.12 0 0\n'
        'IBCS_Resistances:\nDielectrics:\n')


def system(condition, n=160):
    """A matrix with about this condition number, and 40 right-hand sides."""
    rng = np.random.default_rng(3)
    normal = lambda *shape: rng.normal(size=shape)+1j*rng.normal(size=shape)
    left, right = (np.linalg.qr(normal(n, n))[0] for _ in range(2))
    return np.asfortranarray((left*np.geomspace(1., 1./condition, n)) @ right), normal(n, 40)


class SecondSolve(unittest.TestCase):
    def solved(self, condition, noise, diagnostics=True):
        """(factor, number of solves, relative error) where each LU solve is wrong by ``noise``."""
        a, b = system(condition)
        factor = DenseFactor(a, {} if diagnostics else None)
        exact, plain, rng, count = np.linalg.solve(a, b), factor._solve_lu, np.random.default_rng(5), []
        for _ in range(3):
            exact -= np.linalg.solve(a, a @ exact-b)

        def wrong(rhs, trans=0):
            x = plain(rhs, trans)
            count.append(1)
            return x*(1.+noise*rng.uniform(-1., 1., x.shape))
        with patch.object(factor, '_solve_lu', wrong):
            x = factor.solve(b)
        return factor, len(count), (np.linalg.norm(x-exact, axis=0)/np.linalg.norm(exact, axis=0)).max()

    def test_a_good_solution_is_not_polished(self):
        factor, count, error = self.solved(30., 1e-14)
        self.assertGreater(factor.event['max_equilibrated_backward_error'], STRICT_TARGET/10)
        self.assertEqual((count, factor.diagnostics['linear_refinement_steps']), (1, 0))
        self.assertLess(error, SOLUTION_ERROR)

    def test_a_solution_near_the_release_limit_is_corrected(self):
        factor, count, error = self.solved(30., 1e-11)
        self.assertGreater(count, 1)
        self.assertLess(factor.event['max_equilibrated_backward_error'], LOOSE_TARGET)
        self.assertLess(error, 1e-12)

    def test_a_sensitive_matrix_keeps_the_strict_target(self):
        factor, count, _ = self.solved(1e7, 1e-12)
        self.assertEqual(factor._refinement_target(), STRICT_TARGET)
        self.assertGreater(count, 1)
        self.assertLessEqual(factor.event['max_equilibrated_backward_error'], STRICT_TARGET)

    def test_the_bound_on_the_error_holds_between_the_limits(self):
        for condition in (1e2, 1e3, 1e4):      # in the 2-norm; about ten times as much in the 1-norm
            for noise in (1e-15, 1e-14, 1e-13, 1e-12):
                with self.subTest(condition=condition, noise=noise):
                    factor, _, error = self.solved(condition, noise)
                    target = factor._refinement_target()
                    self.assertTrue(STRICT_TARGET <= target <= LOOSE_TARGET)
                    self.assertLessEqual(2*factor.condition*target, SOLUTION_ERROR*(1+1e-12))
                    self.assertLessEqual(factor.event['max_equilibrated_backward_error'], target)
                    self.assertLess(error, SOLUTION_ERROR)

    def test_without_an_estimate_the_target_is_strict(self):
        factor, count, _ = self.solved(30., 1e-12, diagnostics=False)
        self.assertEqual(factor._refinement_target(), STRICT_TARGET)
        self.assertGreater(count, 1)

    def test_the_fields_of_a_body(self):
        def run():
            with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, mesh_strategy='global'), limit_blas=True):
                result = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(KITE)), [6.], np.arange(0., 360., 4.).tolist(),
                                                 geometry_units='meters', compute_condition_number=True)
            samples = result['co_solved_samples']
            return np.array([[s['rcs_amp_real']+1j*s['rcs_amp_imag'] for s in samples[p]] for p in ('VV', 'HH')])
        counts, plain = [], DenseFactor._solve_lu

        def counted(factor, b, trans=0):
            counts[-1] += np.ndim(b) == 2 and b.shape[1] > 8         # not the probes of the condition estimate
            return plain(factor, b, trans)
        fields = []
        with patch.object(DenseFactor, '_solve_lu', counted):
            for error in (SOLUTION_ERROR, 0.):
                counts.append(0)
                with patch.object(dense, 'SOLUTION_ERROR', error):
                    fields.append(run())
        self.assertLess(counts[0], counts[1])
        self.assertLess((abs(fields[0]-fields[1]).max(1)/abs(fields[1]).max(1)).max(), 1e-10)


if __name__ == '__main__':
    unittest.main()
