"""Skeleton solver: linear algebra, kernels, fields against dense LU and its error estimate."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np
import scipy.linalg as la
from scipy.special import hankel2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]

from ghost_backend.compressed import skeleton as sk, skeleton_fields
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d, solve_monostatic_rcs_2d

ANGLES = np.linspace(0., 350., 36).tolist()


def random_matrix(rng, rows, cols):
    return rng.standard_normal((rows, cols))+1j*rng.standard_normal((rows, cols))


def solve(case, frequency, method, degree=1, receivers=None, condition=False, threads=2, **environment):
    """(fields [angle, polarization] or [angle, receiver, polarization], metadata)."""
    from benchmark_twod_asymmetric import geometry
    snapshot, directory, _, units = geometry(case)
    options = dict(basis_order=degree, mesh_strategy='global', assembly_threads=threads, blas_threads=1,
                   factorization='dense' if method == 'dense' else 'compressed', angle_batch_size=48,
                   rhs_compression='auto', dense_residual_storage='memory')
    environment = dict({'GHOST_2D_MIRROR_LU': '0'}, **environment)
    if method == 'skeleton':
        environment['GHOST_COMPRESSED_FORMAT'] = 'skeleton'
    common = dict(material_base_dir=directory, geometry_units=units, strict_quality_gate=False,
                  compute_condition_number=condition)
    with patch.dict(os.environ, environment), execution_scope(options, limit_blas=True), compact_samples():
        if receivers is None:
            result = solve_monostatic_rcs_2d(snapshot, [frequency], ANGLES, **common)
        else:
            result = solve_bistatic_rcs_2d(snapshot, [frequency], ANGLES[::6], receivers, **common)
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']])
    return fields.reshape(-1, 2), result['metadata']


def error_db(fields, reference):
    """Largest level error of each polarization, for fields within 60 dB of the peak."""
    return np.array([skeleton_fields.decibels(np.abs(f-r), r) for f, r in zip(fields.T, reference.T)])


class LinearAlgebra(unittest.TestCase):
    def test_elimination_reproduces_the_schur_complement(self):
        rng = np.random.default_rng(1)
        n, r = 40, 7
        d, u, v = random_matrix(rng, n, n), random_matrix(rng, n, r), random_matrix(rng, n, r)
        g, h = np.asfortranarray(np.vstack([d, v.T])), np.zeros((n+r, 2*r), complex, order='F')
        h[:n, r:] = u
        h[n:, :r] = -np.eye(r)
        relation = sk.eliminate(g, h).full()
        scattering = -la.solve(relation[:, :r], relation[:, r:])
        np.testing.assert_allclose(scattering, -v.T @ la.solve(d, u), rtol=1e-11)

    def test_elimination_survives_a_singular_block(self):
        # An interior resonance of a sub-arc: no scattering matrix, but a relation.
        rng = np.random.default_rng(2)
        n, r = 30, 6
        q = la.qr(random_matrix(rng, n, n))[0]
        d = (q*np.r_[np.ones(n-1), 0]) @ la.qr(random_matrix(rng, n, n))[0]
        u, v = random_matrix(rng, n, r), random_matrix(rng, n, r)
        g, h = np.asfortranarray(np.vstack([d, v.T])), np.zeros((n+r, 2*r), complex, order='F')
        h[:n, r:] = u
        h[n:, :r] = -np.eye(r)
        relation = sk.eliminate(g, h).full()
        self.assertLess(np.abs(relation).max(), 30)
        # Any solution (x, q, f) of the original equations satisfies it.
        x = la.null_space(np.hstack([d, u]), rcond=1e-13)
        x, f = x[:n], x[n:]
        np.testing.assert_allclose(relation @ np.vstack([v.T @ x, f]), 0, atol=1e-12)

    def test_elimination_without_surplus(self):
        h = random_matrix(np.random.default_rng(4), 5, 10)
        relation = sk.eliminate(np.empty((5, 0), complex, order='F'), np.asfortranarray(h)).full()
        np.testing.assert_allclose(relation @ la.null_space(h), 0, atol=1e-13)

    def test_interpolation_is_backward_stable(self):
        # Singular values down to 1e-15: an explicit pseudo-inverse loses eps/tol.
        rng = np.random.default_rng(3)
        left, right = la.qr(random_matrix(rng, 60, 40), mode='economic')[0], la.qr(random_matrix(rng, 80, 40), mode='economic')[0]
        b = (left*np.logspace(0, -15, 40)) @ right.T
        solver = object.__new__(sk.SkeletonSolver)
        solver.tol = 1e-12
        rows, p, more = solver._skeleton(b[:50].copy(), b[50:].copy())
        self.assertTrue(np.all(np.diff(rows) > 0))
        np.testing.assert_array_equal(p[rows], np.eye(len(rows)))
        self.assertLess(np.abs(p @ b[rows]-b[:50]).max(), 1e-12)
        self.assertLess(np.abs(more @ b[rows]-b[50:]).max(), 1e-12)

    def test_tree_keeps_expensive_pairs_together(self):
        xy = np.column_stack([np.arange(200.), np.zeros(200)])
        i = np.arange(199)
        cost = np.ones(199); cost[95:105] = 1e4
        tree = sk.Tree(xy, 128, (np.r_[i, i+1], np.r_[i+1, i]), np.r_[cost, cost])
        cut = tree.stop[tree.left[0]]
        self.assertTrue(70 <= cut <= 95 or 105 < cut <= 130, cut)
        np.testing.assert_array_equal(np.sort(tree.order), np.arange(200))


class Kernels(unittest.TestCase):
    def test_radial_functions(self):
        for k in (20.9+0j, 130.+0j, 32.6-1.55j):
            green = sk.Green(k, 5.)
            r = np.geomspace(1e-7, 5., 4000)
            g, a1, _ = green(r)
            np.testing.assert_allclose(g, .25j*hankel2(0, k*r), rtol=1e-10, atol=1e-13)
            # a1 is the derivative with respect to r**2/2.
            np.testing.assert_allclose(a1*r*r, -.25j*k*r*hankel2(1, k*r), rtol=1e-10, atol=1e-12)

    def test_core_is_smooth_and_only_inside(self):
        green = sk.Green(20.+0j, 2.)
        r = np.linspace(0, .1, 2001)
        delta = np.full(r.shape, .05)
        inside, outside = green(r, delta, False)[0], green(np.maximum(r, 1e-3), None, False)[0]
        np.testing.assert_array_equal(inside[r >= .05], outside[r >= .05])
        self.assertLess(np.abs(np.diff(inside, 4)).max(), 1e-9)


class Fields(unittest.TestCase):
    def check(self, case, frequency, degree=1, limit=1e-4, **kwargs):
        reference, _ = solve(case, frequency, 'dense', degree, **kwargs)
        fields, meta = solve(case, frequency, 'skeleton', degree, **kwargs)
        self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
        self.assertLess(error_db(fields, reference).max(), limit)
        self.assertTrue(0 < meta['residual_norm_max'] < 1e-6, meta['residual_norm_max'])
        return meta

    def test_coated_conductor(self):
        self.check('blob3', 1.)

    def test_conductor_between_regions(self):
        self.check('trap', 6.)

    def test_sheets(self):
        self.check('sheet40', .5)

    def test_separate_dielectrics(self):
        self.check('slabs4', .5)

    def test_quadratic_and_cubic(self):
        self.check('trap', 8., degree=2)
        self.check('kite3', 1., degree=3)

    def test_bistatic(self):
        self.check('kite3', 1., receivers=[0., 47., 133.5, 290.])

    def test_reports_and_reaches_the_target(self):
        reference, _ = solve('kite3', 2., 'dense')
        fields, meta = solve('kite3', 2., 'skeleton', GHOST_SKELETON_TOLERANCE='1e-4', GHOST_SKELETON_TARGET_DB='10')
        rough, evidence = error_db(fields, reference), meta['compressed_factors'][0]['compressed']
        self.assertEqual(evidence['solves'], 1)
        ratio = np.array(evidence['estimated_error_db'])/rough
        self.assertTrue(np.all((ratio > .1) & (ratio < 100)), ratio)
        fields, meta = solve('kite3', 2., 'skeleton', GHOST_SKELETON_TOLERANCE='1e-4')
        evidence = meta['compressed_factors'][0]['compressed']
        self.assertGreater(evidence['solves'], 1)
        self.assertLess(evidence['tolerance'], 1e-5)
        self.assertLess(error_db(fields, reference).max(), 1e-4)

    def test_estimate_sees_directions_the_skeletons_miss(self):
        # Skeletons chosen for the incident directions only must not pass.
        class Blind(sk.SkeletonSolver):
            directions = property(lambda self: self.angles, lambda self, value: None)
        with patch.object(sk, 'SkeletonSolver', Blind):
            _, meta = solve('kite3', 1., 'skeleton', receivers=[0., 47., 133.5, 290.])
        self.assertNotEqual(meta['linear_backend'], 'cpu_skeleton')

    def test_threads_do_not_change_fields(self):
        one, two = (solve('kite3', 1., 'skeleton', threads=t)[0] for t in (1, 3))
        self.assertLess(np.abs(one-two).max(), 1e-12*np.abs(one).max())

    def test_condition_request_uses_the_default_operator(self):
        _, meta = solve('kite3', 1., 'skeleton', condition=True)
        self.assertNotEqual(meta['linear_backend'], 'cpu_skeleton')

    def test_off_by_default(self):
        self.assertFalse(skeleton_fields.selected())
        with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='other'):
            with self.assertRaises(ValueError):
                skeleton_fields.selected()


if __name__ == '__main__':
    unittest.main()
