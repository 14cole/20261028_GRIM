"""Skeleton solver: linear algebra, kernels, fields against dense LU and its error estimate."""
import json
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
from ghost_backend.compressed.skeleton_functionals import media_of
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d, solve_monostatic_rcs_2d

ANGLES = np.linspace(0., 350., 36).tolist()


def random_matrix(rng, rows, cols):
    return rng.standard_normal((rows, cols))+1j*rng.standard_normal((rows, cols))


def outline(points, closed=True):
    after = np.roll(points, -1, 0) if closed else points[1:]
    return '\n'.join('%.15g %.15g %.15g %.15g' % (*a, *b) for a, b in zip(points, after))


def box(width, height, x=0., y=0.):
    """Clockwise rectangle."""
    return np.array([[-width/2, -height/2], [-width/2, height/2], [width/2, height/2], [width/2, -height/2]])+[x, y]


def scene(segments, impedances=(), dielectrics=()):
    """Geometry text in metres from (properties, points[, closed]) and material rows."""
    text = 'Title: test\n\n'
    for i, (properties, points, *closed) in enumerate(segments):
        text += 'Segment: s%d %s\nproperties: %s\n%s\n\n' % (i, properties[0], properties, outline(
            np.asarray(points, float), *closed))
    return text+'IBCS_Resistances:\n%s\n\nDielectrics:\n%s\n' % ('\n'.join(impedances), '\n'.join(dielectrics))


def solve(case, frequency, method, degree=1, receivers=None, condition=False, threads=2, angles=None, strict=False,
          **environment):
    """(fields [angle, polarization] or [angle, receiver, polarization], metadata). ``case`` is a name or a scene."""
    if '\n' in case:
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        snapshot, directory, units = build_geometry_snapshot(*parse_geometry(case)), None, 'meters'
    else:
        from benchmark_twod_asymmetric import geometry
        snapshot, directory, _, units = geometry(case)
    angles = ANGLES if angles is None else angles
    frequencies = [frequency] if np.isscalar(frequency) else frequency
    options = dict(basis_order=degree, mesh_strategy='global', assembly_threads=threads, blas_threads=1,
                   factorization='dense' if method == 'dense' else 'compressed', angle_batch_size=48,
                   rhs_compression='auto', dense_residual_storage='memory')
    environment = dict({'GHOST_2D_MIRROR_LU': '0'}, **environment)
    if method == 'skeleton':
        environment['GHOST_COMPRESSED_FORMAT'] = 'skeleton'
    common = dict(material_base_dir=directory, geometry_units=units, strict_quality_gate=strict,
                  compute_condition_number=condition)
    with patch.dict(os.environ, environment), execution_scope(options, limit_blas=True), compact_samples():
        if receivers is None:
            result = solve_monostatic_rcs_2d(snapshot, frequencies, angles, **common)
        else:
            result = solve_bistatic_rcs_2d(snapshot, frequencies, angles[::6], receivers, **common)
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
        with patch.object(skeleton_fields, 'RESIDUAL', 1.):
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

    def test_off_by_default(self):
        self.assertFalse(skeleton_fields.selected())
        with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='other'):
            with self.assertRaises(ValueError):
                skeleton_fields.selected()


IMPEDANCES = ['1 constant 200 50 0 0', '2 linear 50 0 400 100']
DIELECTRICS = ['1 4 -0.2 1 0', '2 2.5 -0.04 1.3 -0.02', '3 6 -3 1 0']
BODY, CORE = box(.27, .18), box(.2, .12)
SCENES = {
    'conductor': [('2 0 0 0 0', BODY)],
    'impedance': [('2 0 1 0 0', BODY)],
    'taper': [('2 0 2 0 0', BODY)],
    'zones': [('2 0 0 0 0', BODY[:3], False), ('2 0 1 0 0', BODY[[2, 3, 0]], False)],
    'dielectric': [('3 0 0 2 0', BODY)],
    'two dielectrics': [('3 0 0 2 0', BODY), ('3 0 0 3 0', box(.24, .15, .28, .03))],
    'layers': [('3 0 0 1 0', BODY), ('5 0 0 1 2', CORE)],
    'coated conductor': [('3 0 0 1 0', BODY), ('4 0 0 1 0', CORE)],
    'coated impedance': [('3 0 0 3 0', BODY), ('4 0 1 3 0', CORE)],
    'sheet': [('1 0 1 0 0', [[-.24, 0], [-.06, .03], [.21, -.015]], False)],
    'sheet and conductor': [('1 0 1 0 0', [[-.24, .15], [.21, .13]], False), ('2 0 0 0 0', BODY)],
    'sheet and dielectric': [('1 0 1 0 0', [[-.24, .15], [.21, .13]], False), ('3 0 0 2 0', BODY)],
}


class Formulations(unittest.TestCase):
    def check(self, name, frequency=1., **kwargs):
        case = scene(SCENES[name], IMPEDANCES, DIELECTRICS) if name in SCENES else name
        reference, dense = solve(case, frequency, 'dense', condition=True, **kwargs)
        fields, meta = solve(case, frequency, 'skeleton', condition=True, **kwargs)
        self.assertEqual(meta['linear_backend'], 'cpu_skeleton', meta.get('information'))
        self.assertLess(error_db(fields, reference).max(), 1e-4)
        self.assertTrue(meta['quality_gate']['passed'])
        return meta, dense

    def test_every_formulation(self):
        """Fields, and the point coupling of separated unknowns against true coefficients."""
        solvers = []

        class Fine(sk.SkeletonSolver):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **dict(kwargs, leaf=16, order=10))
                solvers.append(self)
        for name in SCENES:
            with self.subTest(name):
                solvers.clear()
                with patch.object(sk, 'SkeletonSolver', Fine):
                    self.check(name, 1.)
                for solver in solvers:
                    rng, near = np.random.default_rng(0), np.zeros((solver.n, solver.n), bool)
                    near[np.repeat(np.arange(solver.n), np.diff(solver.near_ptr)), solver.near_j] = True
                    rows, cols = (np.sort(rng.permutation(solver.n)[:80]) for _ in range(2))
                    far = (solver.leaf_of[rows, None] != solver.leaf_of[cols]) & ~near[np.ix_(rows, cols)]
                    self.assertGreater(far.mean(), .3)
                    for index in range(len(solver.sources)):
                        true = solver._coefficients(np.arange(solver.n), np.arange(solver.n), index)
                        row = np.abs(true).max(1)
                        size = (row[:, None]*np.abs(true/row[:, None]).max(0))[np.ix_(rows, cols)]
                        gap = np.abs(solver._separated(index, rows, cols)-true[np.ix_(rows, cols)])/size
                        # The columns of pinned sheet ends act on nothing and are not described.
                        acting = ~np.isin(cols, media_of(solver.sources[index])[1])
                        self.assertLess(gap[far & acting].max(), 1e-7)

    def test_condition_estimate(self):
        # A sample can miss the worst unknown, hence the loose lower end.
        for name in ('coated conductor', 'layers', 'zones', 'dielectric'):
            meta, dense = self.check(name, 3.)
            for channel in ('VV', 'HH'):
                ratio = (meta['channel_metadata'][channel]['condition_est_max']
                         / dense['channel_metadata'][channel]['condition_est_max'])
                self.assertTrue(.3 < ratio < 1.5, (name, channel, ratio))

    def test_certified_run(self):
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
        snapshot = build_geometry_snapshot(*parse_geometry(scene(SCENES['conductor'])))
        with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='skeleton'), execution_scope(dict(
                factorization='compressed', mesh_strategy='global'), limit_blas=True):
            result = solve_monostatic_rcs_2d_certified(snapshot, [2.], ANGLES, geometry_units='meters')
        self.assertEqual(result['metadata']['linear_backend'], 'cpu_skeleton')
        json.dumps(result['metadata'], sort_keys=True)


class Scenes(unittest.TestCase):
    """Cases that an adversarial review of the first version found to fail."""
    check = Formulations.check

    def test_edge_on_sheets(self):
        # No load at all at 0 and 180 degrees; the gate must still pass.
        for tilt in (0., .3):
            t = np.array([[-.45*np.cos(tilt), -.45*np.sin(tilt)], [.45*np.cos(tilt), .45*np.sin(tilt)]])
            self.check(scene([('1 0 1 0 0', t, False)], IMPEDANCES), strict=True,
                       angles=[np.rad2deg(tilt), 90., 180.+np.rad2deg(tilt), 300.])

    def test_thin_plate(self):
        self.check(scene([('2 0 0 0 0', box(1.5, .003))]))

    def test_sheet_pointing_at_a_dielectric_corner(self):
        tip = np.array([[-.002, 0.], [-.2, -.07], [-.16, .09]])
        self.check(scene([('3 0 0 1 0', tip), ('1 0 1 0 0', [[.002, 0.], [.6, .02]], False)],
                         ['1 constant 1.6 -57 0 0'], ['1 3.7 0 2 0']))

    def test_wire_array(self):
        rng = np.random.default_rng(27)
        turn = -2*np.pi*np.arange(4)/4
        wires = [('2 0 0 0 0', np.column_stack([np.cos(turn+a), np.sin(turn+a)])*.0045+.24*(np.array([i, j])+.2*jitter))
                 for i in range(9) for j in range(5) for a, jitter in [(rng.uniform(0, 6), rng.uniform(-1, 1, 2))]]
        self.check(scene(wires))

    def test_lossy_posts(self):
        # Clusters that nothing else reaches have no skeleton in that medium.
        self.check(scene([('3 0 0 1 0', box(.02, .02, x)) for x in (0., 1., 1.25, 2.25)], (), ['1 10 -60 1 0']))

    def test_tiny_bodies(self):
        # Within one leaf they are exact; split over several they are refused.
        self.check(scene([('3 0 0 1 0', box(1e-5, 1e-5, x)) for x in (0., .4)], (), DIELECTRICS))
        turn = -2*np.pi*np.arange(200)/200
        ring = np.column_stack([np.cos(turn), np.sin(turn)])*1e-4
        fields, meta = solve(scene([('3 0 0 1 0', ring)], (), DIELECTRICS), 1., 'skeleton')
        self.assertNotEqual(meta['linear_backend'], 'cpu_skeleton')
        self.assertTrue(any('replaced the skeleton solver' in x for x in meta['information']))

    def test_sweep_and_metadata(self):
        fields, meta = solve('kite3', [.5, 1.], 'skeleton', condition=True)
        reference, _ = solve('kite3', [.5, 1.], 'dense', condition=True)
        self.assertLess(error_db(fields, reference).max(), 1e-4)
        evidence = json.loads(json.dumps(meta, sort_keys=True))['compressed_factors'][0]['compressed']
        self.assertEqual(evidence['operator'], 'skeleton')
        self.assertLess(evidence['elimination_error'], 1e-13)
        self.assertGreater(meta['experimental_stage_seconds'].get('skeleton_solve', 0) if
                           'experimental_stage_seconds' in meta else 1, 0)

    def test_sheet_pairing_modes(self):
        case = scene(SCENES['sheet and dielectric'], IMPEDANCES, DIELECTRICS)
        reference, _ = solve(case, 2., 'dense')
        for mode in ('separate', 'memory', 'disk'):
            fields, meta = solve(case, 2., 'skeleton', threads=4, GHOST_HMATRIX_SHEET_PAIR=mode)
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertLess(error_db(fields, reference).max(), 1e-4)


class Fallback(unittest.TestCase):
    """Whatever goes wrong, the default operator answers and the metadata say why."""
    @classmethod
    def setUpClass(cls):
        cls.reference = solve('kite3', 1., 'dense')[0]
        cls.default = solve('kite3', 1., 'compressed')[1]['linear_backend']

    def replaced(self, reason, change=None, **environment):
        class Changed(sk.SkeletonSolver):
            def solve(self):
                return change(super().solve())
        with patch.object(sk, 'SkeletonSolver', Changed if change else sk.SkeletonSolver):
            fields, meta = solve('kite3', 1., 'skeleton', condition=True, **environment)
        self.assertEqual(meta['linear_backend'], self.default)
        self.assertTrue(any(reason in x for x in meta['information']), meta['information'])
        self.assertLess(error_db(fields, self.reference).max(), 1e-8)
        self.assertGreater(meta['condition_est_max'], 1)

    def test_non_finite_fields(self):
        for polarization in (0, 1):
            def spoil(fields):
                fields[polarization, 3] = np.nan
                return fields
            self.replaced('Non-finite', spoil)

    def test_singular_system(self):
        def fail(fields):
            raise np.linalg.LinAlgError('singular matrix')
        self.replaced('singular matrix', fail)

    def test_target_out_of_reach(self):
        self.replaced('Estimated error', GHOST_SKELETON_TARGET_DB='1e-13')

    def test_unsupported_equation(self):
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        with patch.object(sk.SkeletonSolver, 'solve', side_effect=Unsupported('not described')):
            self.replaced('not described')

    def test_memory_admission(self):
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        with execution_scope(dict(factorization='compressed'), memory_budget_gib=.15):
            with self.assertRaisesRegex(MemoryError, 'safe allocation limit is 0.15 GiB'):
                solve('kite3', 1., 'skeleton')
        # The default operator is priced again before it takes over.
        plans = []
        real = skeleton_fields.readmit

        def readmit():
            real()
            from ghost_backend.execution.memory_budget import current
            plans.append(current().plan['model'])
        with patch.object(skeleton_fields, 'readmit', readmit), patch.object(
                sk.SkeletonSolver, 'solve', side_effect=Unsupported('not described')):
            _, meta = solve('kite3', 1., 'skeleton')
        self.assertTrue(plans and skeleton_fields.MODEL not in plans, plans)

    def test_checkpoints_know_the_solver(self):
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.twod.checkpoints import input_identity
        arguments = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(scene(SCENES['conductor']))),
                         frequencies_ghz=[1.])
        names = []
        for setting in ({}, dict(GHOST_COMPRESSED_FORMAT='skeleton'),
                        dict(GHOST_COMPRESSED_FORMAT='skeleton', GHOST_SKELETON_TOLERANCE='1e-6')):
            with patch.dict(os.environ, setting):
                names.append(input_identity(arguments, {}, 'double', False))
        self.assertEqual(len(set(names)), 3)


if __name__ == '__main__':
    unittest.main()
