"""Skeleton solver: linear algebra, kernels, fields against dense LU and its error estimate."""
import gc
import json
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import warnings
import weakref

import numpy as np
import scipy.linalg as la
from scipy.special import hankel2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]

from ghost_backend.compressed import skeleton as sk, skeleton_condition, skeleton_fields
from ghost_backend.compressed.skeleton_functionals import media_of
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod.operators import get_assembly_threads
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


def snapshot_of(case):
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    return build_geometry_snapshot(*parse_geometry(case))


def solve(case, frequency, method, degree=1, receivers=None, condition=False, threads=2, angles=None, strict=False,
          limits=None, options=(), coarser=None, **environment):
    """(fields [angle, polarization] or [angle, receiver, polarization], metadata). ``case`` is a name or a scene.

    ``coarser``: panels that many times longer than usual, as the default workflow has them for P2 and P3."""
    if '\n' in case:
        snapshot, directory, units = snapshot_of(case), None, 'meters'
    else:
        from benchmark_twod_asymmetric import geometry
        snapshot, directory, _, units = geometry(case)
    if coarser:
        snapshot = dict(snapshot, _2d_hp_coarsening=float(coarser), _2d_hp_refinements={})
        options = dict(options, mesh_strategy='adaptive')
    angles = ANGLES if angles is None else angles
    frequencies = [frequency] if np.isscalar(frequency) else frequency
    options = dict(dict(basis_order=degree, mesh_strategy='global', assembly_threads=threads, blas_threads=1,
                        factorization='dense' if method == 'dense' else 'compressed', angle_batch_size=48,
                        rhs_compression='auto', dense_residual_storage='memory'), **dict(options))
    environment = dict({'GHOST_2D_MIRROR_LU': '0'}, **environment)
    if method == 'skeleton':
        environment['GHOST_COMPRESSED_FORMAT'] = 'skeleton'
    common = dict(material_base_dir=directory, geometry_units=units, strict_quality_gate=strict,
                  compute_condition_number=condition, quality_thresholds=limits)
    with patch.dict(os.environ, environment), execution_scope(options, limit_blas=True), compact_samples():
        if receivers is None:
            result = solve_monostatic_rcs_2d(snapshot, frequencies, angles, **common)
        else:
            result = solve_bistatic_rcs_2d(snapshot, frequencies, angles[::6], receivers, **common)
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']])
    return fields.reshape(-1, 2), result['metadata']


def walls(size, wall, panels, inner, dielectrics):
    """Two nested rectangles ``wall`` apart, the inner one of kind ``inner``; ``panels`` per (long, short) side."""
    segments = []
    for (kind, materials), extra in ((('3', '1 0'), 2*wall), (inner, 0)):
        corners = box(size[0]+extra, size[1]+extra)
        for i in range(4):
            count = panels[1-i % 2]+(2 if extra else 0)
            segments.append(('%s %d 0 %s' % (kind, count, materials), corners[[i, (i+1) % 4]], False))
    return scene(segments, (), dielectrics)


def cells(across, up, width=.12, height=.1):
    """Rectangles of different dielectrics side by side and above each other: many small blocks of unknowns."""
    region = lambda i, j: j*across+i+1 if 0 <= i < across and 0 <= j < up else 0
    edges = ([(region(i, j), region(i, j-1), [[i, j], [i+1, j]]) for i in range(across) for j in range(up+1)]
             + [(region(i-1, j), region(i, j), [[i, j], [i, j+1]]) for i in range(across+1) for j in range(up)])
    segments = []
    for left, right, ends in edges:
        line = np.array(ends if right else ends[::-1])*[width, height]
        segments.append(('5 0 0 %d %d' % (left, right) if left and right else '3 0 0 %d 0' % (left+right), line, False))
    return scene(segments, (), ['%d %g -.05 1 0' % (i+1, (4, 2.5, 3, 6, 5, 2)[i % 6]+.1*(i//6)) for i in range(across*up)])


def evidence_of(meta):
    return meta['compressed_factors'][0]['compressed']


def observed(change=None, **settings):
    """(patch that uses solvers with other ``settings``, list of the solvers made). ``change`` sees every new solver."""
    made = []

    class Observed(sk.SkeletonSolver):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **dict(kwargs, **settings))
            made.append(self)
            if change:
                change(self)
    return patch.object(sk, 'SkeletonSolver', Observed), made


def magnitudes(solver, index):
    """All coefficients of a small system over the largest one in their row."""
    size = np.abs(solver._coefficients(np.arange(solver.n), np.arange(solver.n), index))
    return size/size.max(1)[:, None]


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

    def test_elimination_ignores_the_units_of_the_rows(self):
        rng = np.random.default_rng(5)
        n, r = 40, 7
        g, h = np.asfortranarray(random_matrix(rng, n+r, n)), np.asfortranarray(random_matrix(rng, n+r, 2*r))
        h[3] *= 1e6                 # a long row of h counts as one
        unit = np.exp2(rng.integers(-20, 20, n+r))[:, None]
        one, other = sk.eliminate(g.copy('F'), h.copy('F')), sk.eliminate(np.asfortranarray(unit*g), np.asfortranarray(unit*h))
        np.testing.assert_array_equal(one.full(), other.full())
        self.assertLess(one.error, 1e-15)

    def test_elimination_reports_wrong_factors(self):
        rng = np.random.default_rng(5)
        g, h = random_matrix(rng, 40, 30), random_matrix(rng, 40, 20)
        error = sk.eliminate(np.asfortranarray(g), np.asfortranarray(h)).error
        self.assertTrue(0 < error < 1e-13, error)
        factor = la.lu_factor

        def wrong(*args, **kwargs):
            lu, swaps = factor(*args, **kwargs)
            lu[7, 7] *= 1+1e-6
            return lu, swaps
        with patch.object(la, 'lu_factor', wrong):
            self.assertGreater(sk.eliminate(np.asfortranarray(g), np.asfortranarray(h)).error, 1e-10)

    def test_interpolation_is_backward_stable(self):
        # Singular values down to 1e-15: an explicit pseudo-inverse loses eps/tol.
        rng = np.random.default_rng(3)
        left, right = la.qr(random_matrix(rng, 60, 40), mode='economic')[0], la.qr(random_matrix(rng, 80, 40), mode='economic')[0]
        b = (left*np.logspace(0, -15, 40)) @ right.T
        solver = object.__new__(sk.SkeletonSolver)
        solver.tol = 1e-12
        rows, p, (more, lost) = solver._skeleton(b[:50].copy(), b[50:].copy())
        self.assertTrue(np.all(np.diff(rows) > 0))
        np.testing.assert_array_equal(p[rows], np.eye(len(rows)))
        self.assertLess(np.abs(p @ b[rows]-b[:50]).max(), 1e-12)
        self.assertLess(np.abs(more @ b[rows]-b[50:]).max(), 1e-12)
        self.assertLess(lost.max(), 2e-12)
        # A functional outside the span of the candidates is reported with the size of what is missing.
        odd = b[50:].copy()
        odd[3] += 1e-6*random_matrix(rng, 1, 80)[0]
        _, _, (more, lost) = solver._skeleton(b[:50].copy(), odd.copy())
        exact = np.linalg.norm(more[3] @ b[rows]-odd[3])
        self.assertAlmostEqual(lost[3]/exact, 1, delta=.2)
        self.assertLess(np.delete(lost, 3).max(), 2e-12)

    def test_tree_keeps_expensive_pairs_together(self):
        xy = np.column_stack([np.arange(200.), np.zeros(200)])
        i = np.arange(199)
        cost = np.ones(199); cost[95:105] = 1e4
        tree = sk.Tree(xy, 128, (np.r_[i, i+1], np.r_[i+1, i]), np.r_[cost, cost])
        cut = tree.stop[tree.left[0]]
        self.assertTrue(70 <= cut <= 95 or 105 < cut <= 130, cut)
        np.testing.assert_array_equal(np.sort(tree.order), np.arange(200))


    def test_tree_never_cuts_a_body_given_one_place(self):
        xy = np.column_stack([np.arange(600.), np.zeros(600)])
        places = xy.copy(); places[250:400] = [325., 0.]
        none = (np.empty(0, int),)*2
        tree = sk.Tree(xy, 128, none, np.empty(0), places)
        leaves = [tree.members(c) for c in np.flatnonzero(tree.left < 0)]
        self.assertEqual(sum(np.any((x >= 250) & (x < 400)) for x in leaves), 1)
        self.assertTrue(all(len(x) <= 128 or len(x) == 150 for x in leaves), [len(x) for x in leaves])


    def test_price_of_separating_panels(self):
        rng = np.random.default_rng(5)
        for n in (1, 40, 200):
            at, length = rng.random((n, 2)), np.round(10.**rng.uniform(-3, -.5, n), 2)+.01
            media = [rng.random(n) < .6 for _ in range(3)]
            price = np.zeros((n, n))
            for a, b, cost in zip(*sk.facing(at, length, media)):
                price[a, b] += cost; price[b, a] += cost
            gap = np.hypot(*(at[:, None]-at).T)
            larger = np.maximum(length[:, None], length)
            shared = sum(np.outer(m, m) for m in np.array(media, float))*~np.eye(n, dtype=bool)
            expected = shared*np.outer(length, length)/np.maximum(gap, .5*larger)**2*(gap <= sk.SIGHT*larger)
            np.testing.assert_allclose(price, expected, atol=1e-12)
        self.assertEqual(sk.SIGHT, 8)

    def test_estimate_from_norms_needs_no_sample_of_the_resonator(self):
        # Ten unknowns with a nearly singular block, none of them sampled.
        rng = np.random.default_rng(6)
        n, few = 600, 60
        a = np.eye(n)+.3*random_matrix(rng, n, n)/n**.5
        a[-1] = a[-2]+1e-6*a[-1]
        error, b, c = 1e-13*random_matrix(rng, n, n), random_matrix(rng, n, 5), random_matrix(rng, n, 5)
        x, z = la.solve(a, b), la.solve(a.T, c)
        true = np.abs(np.sum(z*(error @ x), 0))
        self.assertLess(true.max()/np.abs(np.sum(c*x, 0)).max(), 1e-4)      # still first order
        at = np.sort(rng.choice(n-10, few, replace=False))
        nothing, size = np.zeros((few, 5)), lambda x: np.linalg.norm(x, axis=0)
        estimate = sk.Estimate(error[np.ix_(at, at)], np.full((few, 1), n/few), np.ones(few), (5,), n,
                               np.ones(few, bool), np.linalg.norm(la.inv(a)), 0.)
        estimate.fields(np.arange(5), x[at], nothing, z[at], nothing, size(x), size(z))
        self.assertLess(estimate.size.max(), .01*true.max())
        self.assertTrue(np.all(estimate.whole > .5*true), (estimate.whole, true))
        self.assertLess(estimate.whole.max(), 30*true.max())
        self.assertTrue(.5 < estimate.shift/np.linalg.norm(la.solve(a, error)) < 2)

    def test_estimate_from_norms_where_two_kinds_of_unknowns_meet(self):
        # The equations with the large errors have a small adjoint solution, as between currents and
        # fields of a conductor in a body. The product of the norms would be 1,000 times too large.
        rng = np.random.default_rng(7)
        n, few = 600, 60
        size = np.where(np.arange(n) % 2, 1e3, 1.)[:, None]
        error, x, z = size*random_matrix(rng, n, n), random_matrix(rng, n, 5), random_matrix(rng, n, 5)/size**2
        true = np.abs(np.sum(z*(error @ x), 0))
        at = np.sort(rng.choice(n, few, replace=False))
        nothing, norm = np.zeros((few, 5)), lambda x: np.linalg.norm(x, axis=0)
        estimate = sk.Estimate(error[np.ix_(at, at)], np.full((few, 1), n/few), np.ones(few), (5,), n, np.ones(few, bool), 1., 0.)
        estimate.fields(np.arange(5), x[at], nothing, z[at], nothing, norm(x), norm(z))
        self.assertTrue(np.all(estimate.whole > true), (estimate.whole, true))
        self.assertLess(estimate.whole.max(), 100*true.max())
        self.assertGreater((estimate.spread*norm(x)*norm(z)).min(), 1000*true.max())

    def test_parts_of_the_estimate_from_norms(self):
        rng = np.random.default_rng(8)
        n, few, noise = 500, 50, lambda *shape: random_matrix(rng, *shape)
        x, z, weight = noise(few, 4), noise(few, 3), np.full((few, 1), n/few)
        norm, none = lambda y: np.sqrt(np.sum(weight*np.abs(y)**2, 0)), np.zeros((few, few))

        def whole(error=none, gap=none[:, :4], output=none[:, :3], rounding=0., more=(1, 1)):
            estimate = sk.Estimate(error, weight, np.ones(few), (4, 3), n, np.ones(few, bool), 1., rounding)
            estimate.fields((slice(None), slice(None)), x, gap, z, output, more[0]*norm(x), more[1]*norm(z))
            for i in range(4):          # all pairs of directions are what single pairs are
                one = sk.Estimate(error, weight, np.ones(few), (3,), n, np.ones(few, bool), 1., rounding)
                every = lambda y: np.repeat(y[:, i:i+1], 3, 1)
                one.fields(slice(None), every(x), every(gap), z, output, more[0]*norm(every(x)), more[1]*norm(z))
                np.testing.assert_allclose(estimate.whole[i], one.whole, rtol=1e-5)
                np.testing.assert_allclose(estimate.size[i], one.size, rtol=1e-5)
            return estimate.whole
        alone = lambda y, u: np.sqrt((weight*np.abs(y)**2).T @ np.abs(u)**2)
        gap, output = noise(few, 4), noise(few, 3)
        np.testing.assert_allclose(whole(gap=gap), alone(gap, z), rtol=1e-5)
        np.testing.assert_allclose(whole(output=output), alone(x, output), rtol=1e-5)
        np.testing.assert_allclose(whole(rounding=.1), .1*np.outer(norm(x), norm(z)), rtol=1e-5)
        error = noise(few, few)
        same = whole(error)
        np.testing.assert_allclose(same, whole(error, more=(sk.SEEN, sk.SEEN)), rtol=1e-3)
        for more in ((20, 1), (1, 20)):         # a norm that the sampled unknowns do not account for
            ratio = whole(error, more=more)/same
            self.assertTrue(15 < ratio.min() and ratio.max() < 30, (more, ratio))


class Kernels(unittest.TestCase):
    def test_expansion_for_large_arguments(self):
        for k in (3e3+0j, 2e3-1.5j):
            green = sk.Green(k, .1)
            r = np.linspace(.1, 2., 50)
            g, minus = green._hankel(r, True)
            np.testing.assert_allclose(g, .25j*hankel2(0, k*r), rtol=1e-11)
            np.testing.assert_allclose(minus, .25j*k*hankel2(1, k*r), rtol=1e-11)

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


class Quadrature(unittest.TestCase):
    def test_gauss_order_follows_the_tolerance(self):
        """Coefficients of panels one length apart: the kernels ln r, its slopes and its second derivative."""
        from ghost_backend.twod.basis import values

        def coefficients(order, degree, shift, angle):
            x, w = np.polynomial.legendre.leggauss(order)
            t, turn = (x+1)/2, np.deg2rad(angle)
            basis = np.asarray(values(t, degree), float).reshape(order, degree+1)*(w/2)[:, None]
            gap = np.stack([t, 0*t], 1)[:, None]-np.stack([shift+t*np.cos(turn), 1+t*np.sin(turn)], 1)
            nu, r2 = np.array([-np.sin(turn), np.cos(turn)]), (gap**2).sum(-1)
            kernels = (np.log(r2)/2, gap @ nu/r2, gap[..., 1]/r2, nu[1]/r2-2*gap[..., 1]*(gap @ nu)/r2**2)
            return np.array([basis.T @ k @ basis for k in kernels])
        for degree in (1, 2, 3):
            for tol in (1e-8, 1e-9, 1e-10, 1e-11):
                order = sk.gauss_order(tol, degree)
                worst = max(np.abs(coefficients(order, degree, *place)-coefficients(32, degree, *place)).max()
                            for place in ((0, 0), (.3, 0), (.5, 30), (0, 10), (0, 90)))
                self.assertTrue(tol/300 < worst < 5*tol or worst < 1e-13, (degree, tol, order, worst))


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
        change, made = observed(batch=3)            # directions solved in several blocks
        with change:
            self.check('kite3', 1., receivers=[0., 47., 133.5, 290.])
        self.assertEqual(len(made), 1)              # one elimination for both polarizations

    def test_memory_does_not_grow_with_the_angles(self):
        import tracemalloc
        peak = []

        class Traced(sk.SkeletonSolver):
            def reduce(self):
                cut = super().reduce()
                tracemalloc.start()
                return cut

            def solve(self):
                out = super().solve()
                peak.append(tracemalloc.get_traced_memory()[1]/2**20)
                tracemalloc.stop()
                return out
        with patch.object(sk, 'SkeletonSolver', Traced):
            for count in (128, 3601):
                solve('kite3', .3, 'skeleton', angles=np.linspace(0, 360, count).tolist())
            solve('kite3', .3, 'skeleton', angles=[0.]*6, receivers=np.linspace(0, 360, 3601).tolist())
        self.assertLess(max(peak), peak[0]+4, peak)

    def test_reports_and_reaches_the_target(self):
        reference, _ = solve('kite3', 2., 'dense')
        with patch.object(skeleton_fields, 'RESIDUAL', 1.):
            fields, meta = solve('kite3', 2., 'skeleton', GHOST_SKELETON_TOLERANCE='1e-4', GHOST_SKELETON_TARGET_DB='10')
        rough, evidence = error_db(fields, reference), evidence_of(meta)
        self.assertEqual(evidence['solves'], 1)
        ratio = np.array(evidence['estimated_error_db'])/rough
        self.assertTrue(np.all((ratio > .1) & (ratio < 100)), ratio)
        fields, meta = solve('kite3', 2., 'skeleton', GHOST_SKELETON_TOLERANCE='1e-4')
        evidence = evidence_of(meta)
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

    def test_rows_of_very_different_size(self):
        # A weak foam tube with a wall of two panels: relations with rows that differ by factors of thousands, and
        # fields a million times smaller than what the unknowns could radiate. Rounding decides, and changes
        # with the last digits of the frequency.
        corners = np.arange(8)*np.pi/4-np.pi/20
        ring = np.column_stack([np.cos(corners), np.sin(corners)])[::-1]
        case = scene([('3 25 0 1 0', .0219*ring), ('5 23 0 1 2', .02042*ring)], (), ['1 1.0032 0 1 0', '2 1 0 1 0'])
        directions, errors = dict(angles=np.repeat(np.arange(0, 180, 15.), 6).tolist(), receivers=np.arange(0, 360, .5)), []
        for i in range(3):
            reference = solve(case, 1+i*2.3e-9, 'dense', **directions)[0]
            fields, meta = solve(case, 1+i*2.3e-9, 'skeleton', GHOST_SKELETON_TARGET_DB='1',
                                 GHOST_SKELETON_TOLERANCE='1e-12', **directions)
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            errors.append(error_db(fields, reference))
            whole = np.array(evidence_of(meta)['error_from_norms_db'])
            self.assertTrue(np.all(errors[-1] < skeleton_fields.SURE*whole), (errors, whole))
        self.assertLess(np.mean(errors, 0)[0], 2.2e-5)          # five times that with the rows as they come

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

    def test_open_conductors_of_one_polarization(self):
        # One-sided equations without layers of regions, solved for one polarization at a time.
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization
        bent = [[-.44, 0.], [-.1, .06], [.41, -.03]]
        for flags in ('2 0 1 0 0', '2 0 2 0 0'):
            for degree in (1, 2, 3):
                snapshot, fields = snapshot_of(scene([(flags, bent, False)], IMPEDANCES)), []
                for method in ('dense', 'compressed'):
                    options = dict(basis_order=degree, mesh_strategy='global', factorization=method, assembly_threads=1)
                    with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='skeleton'), execution_scope(options, limit_blas=True):
                        result = solve_monostatic_rcs_2d_single_polarization(snapshot, [2.], ANGLES, 'TM', geometry_units='meters')
                    fields.append(np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag'])] for s in result['samples']]))
                self.assertEqual(result['metadata']['linear_backend'], 'cpu_skeleton')
                self.assertLess(error_db(fields[1], fields[0]).max(), 1e-6)

    def test_condition_of_junctions(self):
        # The largest columns of the inverse belong to the few unknowns where three contours meet.
        x, y, d = .2, .12, .05
        case = scene([('2 30 1 0 0', [[x, 0], [x, -y], [-x, -y], [-x, 0]], False),
                      ('4 30 2 1 0', [[-x, 0], [-x, y], [x, y], [x, 0]], False),
                      ('3 30 0 1 0', [[-x, 0], [-x-d, 0], [-x-d, y+d], [x+d, y+d], [x+d, 0], [x, 0]], False)],
                     IMPEDANCES, DIELECTRICS)
        exact = solve(case, .75, 'dense', 3, condition=True)[1]['condition_est_max']
        with patch.object(skeleton_fields, 'condition_limit', lambda: np.inf):
            _, meta = solve(case, .75, 'skeleton', 3, condition=True)
        self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
        self.assertTrue(1 < skeleton_fields.DOUBT*meta['condition_est_max']/exact < 10, (meta['condition_est_max'], exact))

    def test_condition_estimate(self):
        # A sample can miss the worst unknown, hence the loose lower end.
        x, y, d = .1, .06, .03
        partly = scene([('2 0 0 0 0', [[x, 0], [x, -y], [-x, -y], [-x, 0]], False),
                        ('4 0 0 1 0', [[-x, 0], [-x, y], [x, y], [x, 0]], False),
                        ('3 0 0 1 0', [[-x, 0], [-x-d, 0], [-x-d, y+d], [x+d, y+d], [x+d, 0], [x, 0]], False)],
                       (), DIELECTRICS)
        change, made = observed(tracers=10**6)      # every unknown: the package's own balanced number
        with change, patch.object(skeleton_condition, 'SAMPLE', 10**6), patch.object(skeleton_condition, 'OF_BLOCK', (10**6, 10**6)):
            meta, dense = self.check(partly, 1.)
        solver = made[0]
        for index, number in enumerate(solver.numbers):
            self.assertEqual(len(number.starts), 4)
            size, (total, largest) = magnitudes(solver, index), number._columns(solver.identity, number._beside())
            np.testing.assert_allclose(largest, size.max(0), rtol=1e-9)
            np.testing.assert_allclose(total*largest, np.add.reduceat(size, number.starts, axis=0), rtol=1e-9)
        for channel in ('VV', 'HH'):
            ratio = (meta['channel_metadata'][channel]['condition_est_max']
                     / dense['channel_metadata'][channel]['condition_est_max'])
            self.assertTrue(.8 < ratio < 1.25, (channel, ratio))
        # Pinned ends of sheets make up the largest columns of the inverse, and most of 26 or 54 blocks hold few tracers.
        sheet = scene([('1 250 1 0 0', [[-.225, 0], [.225, 0]], False)], ['1 constant 1 5 0 0'])
        for name, case, frequency, degree, (low, high) in (
                *((name, name, 3., 1, (.3, 2.5)) for name in ('coated conductor', 'layers', 'zones', 'dielectric')),
                ('ends of a sheet', sheet, 8., 1, (.5, 2.5)), ('26 blocks', cells(3, 2), 1., 1, (.5, 2.5)),
                ('54 blocks', cells(4, 3), .5, 2, (.5, 2.))):
            meta, dense = self.check(case, frequency, degree=degree)
            for channel in ('VV', 'HH'):
                ratio = (meta['channel_metadata'][channel]['condition_est_max']
                         / dense['channel_metadata'][channel]['condition_est_max'])
                self.assertTrue(low < ratio < high, (name, channel, ratio))

    def test_condition_beside_coarse_panels(self):
        # A coarse panel beside the many short ones of a small body has the largest columns of the matrix and of its
        # inverse. The number was up to 500 times too small, and runs passed that the other backends refuse.
        # In the last scene one direction dominates the inverse, and the few random sums are small by chance.
        for wide, gap, panels, degree in ((1.5, 3e-4, 100, 1), (1.5, 3e-4, 60, 2), (.6, 4e-4, 91, 1)):
            body = [[-wide, -.15], [-wide, .15], [wide, .15], [wide, -.15]]
            small = np.array([[.225, 0], [.225, .01], [.235, .01], [.235, 0]])+[0, .15+gap]
            case = scene([('2 0 0 0 0', body), ('2 %d 0 0 0' % panels, small)])
            exact = solve(case, 1., 'dense', degree, condition=True)[1]['condition_est_max']
            self.assertGreater(exact, skeleton_fields.CONDITION)
            with self.assertRaisesRegex(ValueError, 'condition_est_max'):
                solve(case, 1., 'skeleton', degree, condition=True, strict=True)
            with patch.object(skeleton_fields, 'condition_limit', lambda: np.inf):
                meta = solve(case, 1., 'skeleton', degree, condition=True)[1]
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertTrue(.5 < meta['condition_est_max']/exact < 2, (panels, degree, meta['condition_est_max'], exact))
        change, made = observed()
        with change:
            solve('kite3', 1., 'skeleton')
        self.assertEqual(len(made[0]._crowded_places()), 0)     # none where the panels are alike

    def test_condition_on_coarse_meshes(self):
        # P3 elements on long panels. Under three coats the largest columns of the inverse belong to the outer fluxes
        # inside the panels, a tenth of the unknowns. No tracer was among them, and the number was five times too small.
        coats = scene([(p, box(w, w-3)*.299792458) for p, w in (
            ('3 0 0 1 0', 4.3), ('5 0 0 1 2', 4.2), ('5 0 0 2 3', 4.1), ('4 0 0 3 0', 4.))], (),
            ['1 4 -.2 1 0', '2 2.5 -.04 1.3 -.02', '3 3 -.1 1 0'])
        for case, frequency, coarser in ((coats, 1., 4), ('kite3', 1.5, None)):
            exact = solve(case, frequency, 'dense', 3, condition=True, coarser=coarser)[1]['channel_metadata']
            change, made = observed()
            with change, patch.object(skeleton_fields, 'condition_limit', lambda: np.inf):
                meta = solve(case, frequency, 'skeleton', 3, condition=True, coarser=coarser)[1]
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            for channel in ('VV', 'HH'):
                ratio = meta['channel_metadata'][channel]['condition_est_max']/exact[channel]['condition_est_max']
                self.assertTrue(.4 < ratio < 2.5, (frequency, channel, ratio))
            solver, mine = made[0], made[0].tracers
            kinds = solver._kinds()
            count = np.bincount(kinds[mine], minlength=kinds.max()+1)
            self.assertEqual(len(count), 2 if case == 'kite3' else 14)
            self.assertGreater((count/np.bincount(kinds)).min(), .4*len(mine)/solver.n)
            # The tracers around the unknown of a column stand for no more unknowns than there are.
            weight = solver.numbers[0]._weights()
            away = np.hypot(*(solver.xy[mine][:, None]-solver.xy[mine]).transpose(2, 0, 1))
            every = np.hypot(*(solver.xy[:, None]-solver.xy[mine]).transpose(2, 0, 1))
            around = np.sum(np.where(away <= solver.length[mine], weight, 0), axis=0)
            self.assertTrue(np.all(around <= np.sum(every <= solver.length[mine], axis=0)+1e-9))

    def test_condition_of_a_coated_airfoil(self):
        # Eight blocks of 2 to 700 unknowns whose coefficients differ by many orders. The largest entry of a column
        # can lie in a block across the coat, beyond the leaf and its neighbours, and tracers of two blocks can meet
        # in one point. Each of these made the number several times too large.
        change, made = observed()
        for degree, frequency in ((3, .05), (3, .2), (1, .5)):
            with change, patch.object(skeleton_fields, 'condition_limit', lambda: np.inf):
                meta = solve('foil', frequency, 'skeleton', degree, condition=True)[1]
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            dense = solve('foil', frequency, 'dense', degree, condition=True)[1]
            for channel in ('VV', 'HH'):
                ratio = (meta['channel_metadata'][channel]['condition_est_max']
                         / dense['channel_metadata'][channel]['condition_est_max'])
                self.assertTrue(.5 < ratio < 2, (degree, frequency, channel, ratio))
        number = made[0].numbers[0]
        beside, tracers = number._beside(), made[0].tracers
        self.assertEqual(len(number.starts), 8)
        self.assertGreater((number._columns(tracers, beside)[1]/beside[1][tracers]).max(), 1.5)

    def test_condition_number_only_on_request(self):
        for wanted in (False, True):
            change, made = observed()
            with change:
                solve(scene(SCENES['layers'], IMPEDANCES, DIELECTRICS), 1., 'skeleton', condition=wanted)
            self.assertEqual([bool(made[0].numbers), len(made[0].condition)], [wanted, 2*wanted])

    def test_norms_from_random_sums(self):
        # Four random loads and sums over all unknowns, against every unknown and the dense inverse.
        ratios, real = [], sk.Estimate.fields

        def fields(estimate, at, density, gap, adjoint, output, size, adjoint_size):
            for exact, sums in ((density, size), (adjoint, adjoint_size)):
                ratios.append(np.sqrt(np.mean(sums**2)/np.mean(np.sum(np.abs(exact)**2, 0))))
            real(estimate, at, density, gap, adjoint, output, size, adjoint_size)
        for name in ('coated conductor', 'layers', 'zones'):
            change, made = observed(tracers=10**6)
            case = scene(SCENES[name], IMPEDANCES, DIELECTRICS)
            with change, patch.object(sk.Estimate, 'fields', fields):
                solve(case, 1., 'skeleton')
            solver, every = made[0], np.arange(made[0].n)
            for index in range(2):
                row, col = solver.unit[index]
                use = solver.active[index]
                dense = (solver._coefficients(every, every, index)/row[:, None]/col)[np.ix_(use, use)]
                ratios.append(solver.error[index].inverse/np.linalg.norm(la.inv(dense)))
        self.assertGreater(len(ratios), 12)
        self.assertTrue(.25 < min(ratios) and max(ratios) < 3, ratios)

    def test_memory_plan_covers_the_last_system(self):
        plans, real = [], skeleton_fields.forecast

        def forecast(*args, **kwargs):
            plans.append(real(*args, **kwargs))
            return plans[-1]
        apart = scene([('2 0 1 0 0', BODY), ('2 0 3 0 0', BODY+[.5, 0])], IMPEDANCES+['3 constant 100 0 0 0'])
        with patch.object(skeleton_fields, 'forecast', forecast):
            for name in ('zones', 'taper', 'coated impedance', apart):
                change, made = observed()
                with change:
                    solve(scene(SCENES[name], IMPEDANCES, DIELECTRICS) if name in SCENES else name, 6., 'skeleton')
                self.assertLess(evidence_of({'compressed_factors': [dict(compressed=made[0].stats)]})['final'],
                                1.05*plans[-1]['final_system'], name[:20])
        self.assertEqual(len(made[0].media[0]), 1)  # two bodies, each with a single law

    def test_memory_plan_counts_regions_not_sheets(self):
        real, models = skeleton_fields.storage_model, []

        def storage_model(*args):
            models.append(real(*args))
            return models[-1]
        # Every sheet and every material has a number of its own; what lies inside a cluster costs it nothing.
        strips = [('1 0 1 0 0', [[.4*i, 0], [.4*i+.2, 0]], False) for i in range(12)]
        rods = [('3 0 0 %d 0' % (i+1), box(.1, .1, .4*i)) for i in range(12)]
        for segments, media in ((strips, 1), (rods, 13)):
            with patch.object(skeleton_fields, 'storage_model', storage_model):
                _, meta = solve(scene(segments, IMPEDANCES, ['%d %g 0 1 0' % (i+1, 2+.1*i) for i in range(12)]), 1., 'skeleton')
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertEqual(models[-1]['media'], media)
            self.assertLess(models[-1]['joined'][0], 2*evidence_of(meta)['final'])

    def test_boundary_densities(self):
        # They need the default operator, whatever is selected.
        from ghost_backend.twod.solver import compute_boundary_densities
        scenes = dict(SCENES, strip=[('2 0 0 0 0', [[-.2, 0], [.2, .01]], False)])
        served = 0
        for name, segments in scenes.items():
            for polarization in ('TE', 'TM'):
                results = []
                for setting in ({}, dict(GHOST_COMPRESSED_FORMAT='skeleton')):
                    with patch.dict(os.environ, setting), execution_scope(dict(factorization='compressed')):
                        try:
                            result = compute_boundary_densities(snapshot_of(scene(segments, IMPEDANCES, DIELECTRICS)), 1.,
                                                                30., polarization, geometry_units='meters')
                            results.append((result['density_real'], result['density_imag']))
                        except ValueError as exc:
                            results.append(str(exc))
                served += not isinstance(results[0], str)
                self.assertEqual(*results, (name, polarization))
        self.assertGreater(served, 12)

    def test_certified_run(self):
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
        snapshot = build_geometry_snapshot(*parse_geometry(scene(SCENES['conductor'])))
        with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='skeleton'), execution_scope(dict(
                factorization='compressed', mesh_strategy='global'), limit_blas=True):
            result = solve_monostatic_rcs_2d_certified(snapshot, [2.], ANGLES, geometry_units='meters')
        self.assertEqual(result['metadata']['linear_backend'], 'cpu_skeleton')
        json.dumps(result['metadata'], sort_keys=True)

    def test_adaptive_run(self):
        # Densities are asked for only if the mesh has to be refined.
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.twod import solver
        snapshot = build_geometry_snapshot(*parse_geometry(scene(SCENES['conductor'])))
        real, refusals = solver._finish_certified_2d_pair, []

        def finish(*args, **kwargs):
            if refusals:
                raise ValueError(refusals.pop())
            return real(*args, **kwargs)

        def run(**environment):
            with patch.dict(os.environ, environment), execution_scope(dict(
                    factorization='compressed', mesh_strategy='adaptive'), limit_blas=True), patch.object(
                    solver, '_finish_certified_2d_pair', finish):
                result = solver.solve_monostatic_rcs_2d_certified(snapshot, [15.], ANGLES, geometry_units='meters')
            fields = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in result['samples']])
            return fields.reshape(-1, 2), result['metadata']
        for refused in ([], ['Certified 2-D mesh convergence failed: (test)']):
            refusals[:] = refused
            reference, default = run()
            refusals[:] = refused
            fields, meta = run(GHOST_COMPRESSED_FORMAT='skeleton')
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertLess(error_db(fields, reference).max(), 1e-4)
            steps, usual = (m['adaptive_mesh']['steps'] for m in (meta, default))
            refinements = len(usual)-2
            self.assertGreaterEqual(refinements, len(refused))
            self.assertEqual([x['indicators_computed'] for x in steps], [False, False]+[True, False]*refinements)
            self.assertEqual(steps[-1]['panels'], usual[-1]['panels'])


class Scenes(unittest.TestCase):
    """Cases that an adversarial review of the first version found to fail."""
    def check(self, case, frequency=1., **kwargs):
        meta, _ = Formulations.check(self, case, frequency, **kwargs)
        self.assertEqual(evidence_of(meta)['solves'], 1)

    def test_fine_stretch_beside_coarse_panels(self):
        # A step in panel length: the core of a tiny panel is many panels wide.
        w = .299792458
        corners = np.array([[0, 0], [0, .46], [1.48, .46], [1.824, .46], [2.12, .46], [2.12, 0]])*w
        case = scene([('2 %d 0 0 0' % (177 if i == 2 else 0), corners[[i, (i+1) % 6]], False) for i in range(6)])
        for settings, limit in (({}, 1e-6), (dict(tracers=10**6), 1e-6)):
            change, made = observed(**settings)
            with change:
                fields, meta = solve(case, 1., 'skeleton')
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertLess(error_db(fields, solve(case, 1., 'dense')[0]).max(), limit)
        # Every represented coefficient, not only those of the sampled unknowns.
        self.assertLess(max(np.abs(x).max() for x in made[0].mismatch), 1e-8)

    def test_walls_one_panel_thick(self):
        # Panels just beyond the near zone need the most Gauss points, and only few of them are cut apart.
        conductor, air = ('4', '1 0'), ('5', '1 2')
        around = np.arange(0., 360., 2.).tolist()
        w = .299792458
        a, length = 2*.0225*w/(2*np.pi), 2*.0225*w/(2*np.pi)/60
        for case, frequency, angles in (
                (walls((.0636, .00218), .000437, (146, 5), conductor, ['1 1.05 0 1 0']), .4, ([0.], around)),
                (walls((.02841, .0009934), .0001991, (143, 5), conductor, ['1 1.5 0 1 0']), .1, (around, None)),
                (walls((a, .3*a), 1.03*length, (60, 18), air, ['1 3 0 1 0', '2 1 0 1 0']), 1., (around, None)),
                (walls((.0095*w, .0095*w*.035), .0095*w/143*.55, (143, 5), conductor, ['1 1.5 0 1 0']), 1., (around, None))):
            reference = solve(case, frequency, 'dense', angles=angles[0], receivers=angles[1])[0]
            fields, meta = solve(case, frequency, 'skeleton', angles=angles[0], receivers=angles[1])
            self.assertEqual((meta['linear_backend'], evidence_of(meta)['solves']), ('cpu_skeleton', 1))
            error = error_db(fields, reference)
            self.assertLess(error.max(), 2e-5)
            self.assertTrue(np.all(error < skeleton_fields.SURE*np.array(evidence_of(meta)['error_from_norms_db'])))

    def test_poor_candidates_are_completed(self):
        # One value and one slope per panel do not determine its moments; no error estimate is needed to see that.
        reference = solve('kite3', 1., 'dense')[0]
        full, (change, made) = [], observed()
        real = sk.SkeletonSolver._skeleton

        def skeleton(solver, b, other=None):
            full.append(other is not None)
            return real(solver, b, other)
        with change, patch.multiple(sk, CLOSE=0., FEW=lambda q: ([q//2], [q//2])), patch.object(
                sk.SkeletonSolver, '_skeleton', skeleton):
            fields, meta = solve('kite3', 1., 'skeleton')
        self.assertEqual((meta['linear_backend'], evidence_of(meta)['solves']), ('cpu_skeleton', 1))
        self.assertGreater(sum(full), 1.3*np.sum(made[0].tree.left < 0))
        self.assertLess(error_db(fields, reference).max(), 1e-6)

    def test_cuts_follow_the_scene(self):
        # A stack of slabs is cut between slabs or across all of them, whatever its direction: the cut that
        # separates the least. A coating couples its two faces, and nothing couples across a conductor.
        turn = np.deg2rad(23)
        turn = np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
        slabs = scene([('3 0 0 1 0', box(1., .02, 0, .2*i) @ turn) for i in range(4)], (), DIELECTRICS)
        change, made = observed()
        with change:
            solve(slabs, 1., 'skeleton')
        solver, tree = made[0], made[0].tree
        slab = np.round((solver.xy @ turn.T)[:, 1]/.2)
        for c in np.flatnonzero(tree.level == 1):
            self.assertEqual(len(np.unique(slab[tree.members(c)])), 2)
        self.assertFalse(len(solver.near_load()[0]) and solver.near_load()[0][0])
        thin = .002
        coated = scene([('3 0 0 1 0', box(.4, 3*thin)), ('4 0 0 1 0', box(.4-2*thin, thin))], (), DIELECTRICS)
        change, made = observed(leaf=8)
        with change:
            solve(coated, 1., 'skeleton')
        solver = made[0]
        touch = np.zeros((solver.n, len(solver.panels.length)), int)
        sides = [np.zeros_like(touch) for _ in solver.media[0]]
        for media in solver.media:
            for side, medium in zip(sides, media):
                for f in (medium.row, medium.col):
                    side[np.repeat(np.arange(solver.n), np.diff(f['ptr'])), f['elem']] = 1
        used = [side.any(1) for side in sides]
        i, j = np.repeat(np.arange(solver.n), np.diff(solver.near_ptr)), solver.near_j
        panel = (sum(sides)[i]*sum(sides)[j]).any(1)
        self.assertTrue(len(i) and np.all(np.any([u[i] & u[j] for u in used], axis=0) | panel))
        self.assertTrue(np.all(np.isin(j*solver.n+i, i*solver.n+j)))      # symmetric

    def test_close_panels_medium_by_medium(self):
        # Two layers thinner than a panel: the conductor and the outer face are close, but share no medium.
        w = .299792458
        case = scene([('4 0 0 1 0', box(w, .1*w)), ('5 0 0 2 1', box(1.01*w, .11*w)), ('3 0 0 2 0', box(1.02*w, .12*w))],
                     (), DIELECTRICS)
        change, made = observed(leaf=16)
        with change:
            solve(case, 1., 'skeleton')
        s, p = made[0], made[0].panels
        count = len(p.length)
        a, b = np.divmod(np.arange(count**2), count)
        close = (sk._segment_distance(p.p0[a], p.p1[a], p.p0[b], p.p1[b])
                 < np.maximum(s.extent[a], s.extent[b])).reshape(count, count).astype(float)
        touch = np.zeros((len(s.media[0]), s.n, count))
        for media in s.media:
            for m, medium in enumerate(media):
                for f in (medium.row, medium.col):
                    touch[m, np.repeat(np.arange(s.n), np.diff(f['ptr'])), f['elem']] = 1
        apart = s.leaf_of[:, None] != s.leaf_of
        by_medium = sum(t @ close @ t.T for t in touch) > 0
        together = touch.max(0)
        expected = (by_medium | (together @ together.T > 0)) & apart
        found = np.zeros((s.n, s.n))
        np.add.at(found, (np.repeat(np.arange(s.n), np.diff(s.near_ptr)), s.near_j), 1)
        np.testing.assert_array_equal(found, expected)
        self.assertGreater(np.sum((together @ close @ together.T > 0) & apart), 1.05*expected.sum())

    def test_places_where_panels_meet(self):
        square, third = box(.2, .2), [.3*np.array([np.cos(t), np.sin(t)]) for t in np.deg2rad([90, 210, 330])]
        touching = scene([('2 0 0 0 0', square), ('2 0 0 0 0', square+[.2, .2])])
        star = scene([('5 0 0 1 2', [[0, 0], third[0]], False),
                      ('3 0 0 1 0', [[0, 0], third[1], [-.5, .2], third[0]], False),
                      ('3 0 0 2 0', [third[0], [.5, .2], third[2], [0, 0]], False)], (), DIELECTRICS)
        for case, places in ((touching, [[.1, .1]]), (star, [[0, 0], third[0]])):
            change, made = observed()
            with change:
                solve(case, 1., 'skeleton')
            away = np.min([np.hypot(*(made[0].xy-place).T) for place in places], axis=0)
            there = away < 1e-9
            special, junction = made[0]._singular_places()
            self.assertTrue(there.any() and special[there].all())
            self.assertTrue(junction[there].all() and np.sum(junction & ~there) > 2)     # the panels that meet
            self.assertLess(away[junction].max(), 1.01*made[0].panels.length.max())
            self.assertTrue(made[0].tracer[junction].all())     # with certainty
            self.assertTrue(np.all(made[0].weight[np.isin(made[0].tracers, np.flatnonzero(junction))] == 1))

    def test_sample_does_not_alias_with_the_unknowns(self):
        # Traces and fluxes alternate along the tree of a smooth, evenly meshed body.
        turn = -2*np.pi*np.arange(320)/320
        case = scene([('3 0 0 1 0', np.column_stack([np.cos(turn), np.sin(turn)])*.3)], (), DIELECTRICS)
        change, made = observed()
        with change:
            solve(case, 1., 'skeleton')
        share = np.mean(made[0].tracers < made[0].n//2)
        self.assertTrue(.3 < share < .7, share)
        self.assertLess(abs(np.diff(np.bincount(made[0]._kinds()[made[0].tracers]))[0]), 3)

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
        # Within one leaf they are exact, and no cut passes through them.
        self.check(scene([('3 0 0 1 0', box(1e-5, 1e-5, x)) for x in (0., .4)], (), DIELECTRICS), limits=dict(condition_est_max=1e9))

        def ring(sides, radius):
            turn = -2*np.pi*np.arange(sides)/sides
            return np.column_stack([np.cos(turn), np.sin(turn)])*radius
        wires = [('2 0 0 0 0', ring(17, 5e-4)+[x, .076]) for x in np.linspace(-.3, .28, 9)]
        self.check(scene([('2 0 0 0 0', box(.66, .15))]+wires))
        with warnings.catch_warnings():     # all unknowns at one place
            warnings.simplefilter('error', RuntimeWarning)
            self.check(scene([('2 0 0 0 0', box(1e-3, 1e-3, .2, .1))]))
            strip = scene([('1 1 1 0 0', [[0, 0], [.01, 0]], False)], IMPEDANCES)   # no unknown in VV
            self.check(strip, options=dict(mesh_grading=False))
        # With too many unknowns for a leaf they are refused.
        fields, meta = solve(scene([('3 0 0 1 0', ring(400, 1e-4))], (), DIELECTRICS), 1., 'skeleton')
        self.assertNotEqual(meta['linear_backend'], 'cpu_skeleton')
        self.assertTrue(any('replaced the skeleton solver' in x for x in meta['information']))

    def test_sweep_and_metadata(self):
        fields, meta = solve('kite3', [.5, 1.], 'skeleton', condition=True)
        reference, _ = solve('kite3', [.5, 1.], 'dense', condition=True)
        self.assertLess(error_db(fields, reference).max(), 1e-4)
        evidence = evidence_of(json.loads(json.dumps(meta, sort_keys=True)))
        self.assertEqual(evidence['operator'], 'skeleton')
        self.assertTrue(0 < evidence['elimination_error'] < 1e-13)
        self.assertEqual(evidence['target_db'], 1e-4)
        self.assertGreater(meta['runtime_profile']['stage_seconds']['skeleton_solve'], 0)
        for channel in ('VV', 'HH'):
            self.assertEqual(meta['channel_metadata'][channel]['dense_condition_methods'], ['equilibrated_1norm_sampled_unknowns'])

    def test_right_hand_sides_are_counted_like_those_of_other_backends(self):
        counts = []
        for method in ('compressed', 'skeleton'):
            _, meta = solve('kite3', 1., method, angles=np.arange(100.).tolist())
            counts.append([meta[k] for k in ('dense_rhs_batch_count', 'dense_rhs_column_count', 'dense_max_rhs_columns')]
                          + [(x['rhs_batches'], x['max_rhs_columns']) for x in meta['compressed_factors']])
        self.assertEqual(*counts)
        self.assertEqual(counts[1][1:3], [200, 48])

    def test_sheet_pairing_modes(self):
        case = scene(SCENES['sheet and dielectric'], IMPEDANCES, DIELECTRICS)
        reference, _ = solve(case, 2., 'dense')
        for mode in ('separate', 'memory', 'disk'):
            fields, meta = solve(case, 2., 'skeleton', threads=4, GHOST_HMATRIX_SHEET_PAIR=mode)
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertLess(error_db(fields, reference).max(), 1e-4)


class Acceptance(unittest.TestCase):
    """Which solves are returned, repeated or replaced, with a solver of given error and residual."""
    def attempts(self, cautious=1e-6, factor=.1, residual=1e-9, rounding=1e-16, limit=None, whole=1e-6, shift=1e-6,
                 **environment):
        """((tolerance, finer) of every solve, accepted) for a cautious error in dB.

        ``cautious``, ``residual``, ``whole`` (the error from norms in dB) and ``shift``
        may differ between the polarizations.
        """
        seen, (size, norms) = [], (10**(np.broadcast_to(x, 2)/20)-1 for x in (cautious, whole))

        class Stub:
            def __init__(self, *args, tol, finer, **kwargs):
                seen.append((tol, finer))
                self.stats, self.condition = dict(elimination_error=1e-16), [1.]
                self.error = [SimpleNamespace(size=np.full(3, x), factor=factor, bound=1., whole=np.full(3, y), shift=z)
                              for x, y, z in zip(size, norms, np.broadcast_to(shift, 2))]
                self.residual = [np.full(3, x) for x in np.broadcast_to(residual, 2)]
                self.stats['elimination_error'] = rounding
                self.workers = self.batch = 1

            def solve(self):
                return np.ones((2, 3), complex)
        shared = object.__new__(skeleton_fields.SharedSolve)
        shared.oracle = shared.xy = shared.checkpoint = shared.key = None
        shared.reason, shared.evidence, shared.sizes, shared.space = '', dict(solves=0), (), None
        solver = skeleton_fields.honor_quality(lambda quality_thresholds: shared.amplitudes(np.zeros(3), None))
        with patch.object(sk, 'SkeletonSolver', Stub), patch.dict(os.environ, environment):
            fields = solver(None if limit is None else dict(residual_norm_max=limit))
        self.assertEqual(shared.evidence['solves'], len(seen))
        return [(float('%.3g' % tol), finer) for tol, finer in seen], fields is not None

    def test_accepted(self):
        self.assertEqual(self.attempts(), ([(1e-10, 0)], True))
        self.assertEqual(self.attempts(cautious=.99e-5, residual=4.9e-7), ([(1e-10, 0)], True))

    def test_cautious_error_decides(self):
        # The corrected estimate would pass, the plain one times ten does not.
        for cautious in (1.01e-5, (1.01e-5, 0), (0, 1.01e-5)):
            self.assertEqual(self.attempts(cautious=cautious), ([(1e-10, 0), (1e-11, 2)], False))

    def test_error_from_norms_decides(self):
        # A resonator that the sample missed.
        for whole in (2.1e-5, (2.1e-5, 0), (0, 2.1e-5)):
            self.assertEqual(self.attempts(whole=whole), ([(1e-10, 0), (1e-11, 2)], False))
        self.assertEqual(self.attempts(whole=1.9e-5), ([(1e-10, 0)], True))

    def test_change_of_the_inverse_decides(self):
        # First-order estimates mean nothing beyond.
        for shift in (.11, (.11, 0), (0, .11), np.nan):
            self.assertEqual(self.attempts(shift=shift), ([(1e-10, 0), (1e-11, 2)], False))
        self.assertEqual(self.attempts(shift=.09), ([(1e-10, 0)], True))

    def test_residual_decides(self):
        for residual in (5.1e-7, (5.1e-7, 0), (0, 5.1e-7)):
            self.assertEqual(self.attempts(residual=residual), ([(1e-10, 0), (1e-11, 2)], False))
        self.assertEqual(self.attempts(residual=1e-9, limit=1e-9), ([(1e-10, 0), (1e-11, 2)], False))
        self.assertEqual(self.attempts(residual=4e-7, limit=1.), ([(1e-10, 0)], True))

    def test_rounding_decides(self):
        # A wrong elimination shows in no estimate from the relations it makes.
        self.assertEqual(self.attempts(rounding=9e-12), ([(1e-10, 0)], True))
        self.assertEqual(self.attempts(rounding=1.1e-11), ([(1e-10, 0), (1e-11, 2)], False))

    def test_defaults_of_the_gate(self):
        # Limits that this module repeats, and what a repeated solve adds.
        from ghost_backend.twod.solver import evaluate_quality_gate
        usual = evaluate_quality_gate({})['thresholds']
        self.assertEqual(skeleton_fields.condition_limit(), usual['condition_est_max'])
        self.assertEqual(2*skeleton_fields.residual_limit(), usual['residual_norm_max'])
        change, made = observed()
        with change:
            _, meta = solve('kite3', 1., 'skeleton', GHOST_SKELETON_TARGET_DB='1e-13')
        self.assertEqual([s.tol for s in made], [1e-10, 1e-11])
        self.assertEqual([s.panels.order for s in made], [sk.gauss_order(1e-10, 1), sk.gauss_order(1e-11, 1)+2])

    def test_deep_fields_count(self):
        # An error of 1e-6 of the peak is large at -50 dB and ignored below -60 dB.
        for level, expected in ((0, 1e-6), (-50, 10**-3.5), (-60, 1e-3), (-80, 1e-3)):
            db = skeleton_fields.decibels(np.array([0, 1e-6]), np.array([1, 10**(level/20)]))
            self.assertAlmostEqual(db/(20*np.log10(1+expected)), 1, 6)

    def test_other_tolerances(self):
        for tol, expected in (('1e-3', [(1e-3, 0), (1e-5, 2), (1e-7, 2), (1e-9, 2), (1e-11, 2)]),
                              ('1e-11', [(1e-11, 0), (1e-11, 2)]), ('1e-12', [(1e-12, 0), (1e-12, 2)])):
            self.assertEqual(self.attempts(cautious=1., GHOST_SKELETON_TOLERANCE=tol), (expected, False))

    def test_settings_are_read_before_the_solve(self):
        for name, value, message in (('TARGET_DB', 'abc', "TARGET_DB must be positive and finite, not 'abc'"), ('TARGET_DB', '0', 'positive'),
                                     ('TARGET_DB', 'nan', 'positive'), ('TARGET_DB', 'inf', 'finite'), ('TOLERANCE', '1', 'TOLERANCE must lie between'),
                                     ('TOLERANCE', 'x', "between 1e-12 and 1e-3, not 'x'")):
            with patch.object(sk, 'SkeletonSolver', side_effect=AssertionError('a solve was started')):
                with self.assertRaisesRegex(ValueError, message):
                    solve('kite3', 1., 'skeleton', **{'GHOST_SKELETON_'+name: value})
        with patch.dict(os.environ, GHOST_SKELETON_TARGET_DB=' ', GHOST_SKELETON_TOLERANCE=''):
            self.assertEqual((skeleton_fields.target(), skeleton_fields.tolerance()), (1e-4, 1e-10))

    def test_cancellation(self):
        class Canceled(Exception):
            pass
        for threads in (1, 3):
            calls = []

            def change(solver):
                def checkpoint():
                    calls.append(1)
                    if len(calls) > 3:
                        raise Canceled
                solver.checkpoint = checkpoint
            with observed(change)[0], self.assertRaises(Canceled):
                solve('kite3', 1., 'skeleton', threads=threads)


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
        return meta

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

    def test_rounding_counts_as_residual(self):
        def spoil(solver):
            solver.rounding.append(1e-3)
        with observed(spoil)[0]:
            fields, meta = solve('kite3', 1., 'skeleton')
        self.assertEqual(meta['linear_backend'], self.default)
        self.assertTrue(any('sampled residual 1.0e-03' in x for x in meta['information']), meta['information'])

    def test_estimate_allows_for_rounding(self):
        with patch.object(sk, 'NOISE', 1e-3):
            self.replaced('Estimated error')

    def test_wrong_factors_are_noticed(self):
        # One inexact factorization, in a merge or in the last system, leads to another solve.
        factor, rng = la.lu_factor, np.random.default_rng(0)
        for place in ('merge', 'last'):
            state = dict(on=False, hit=False)

            def spoiled(a, **kwargs):
                lu, swaps = factor(a, **kwargs)
                if state['on'] and not state['hit']:
                    state['hit'] = True
                    lu *= 1+1e-6*rng.standard_normal(lu.shape)
                return lu, swaps

            class Changed(sk.SkeletonSolver):
                def _parent(self, c):
                    state['on'] = place == 'merge'
                    super()._parent(c)
                    state['on'] = False

                def reduce(self):
                    cut = super().reduce()
                    state['on'] = place == 'last'
                    return cut
            with patch.object(sk, 'SkeletonSolver', Changed), patch.object(la, 'lu_factor', spoiled):
                fields, meta = solve('kite3', 1., 'skeleton', threads=1)
            self.assertTrue(state['hit'])
            self.assertEqual((meta['linear_backend'], evidence_of(meta)['solves']), ('cpu_skeleton', 2))
            self.assertLess(error_db(fields, self.reference).max(), 1e-7)

    def test_sharp_resonances_are_left_to_the_default_operator(self):
        # The norms are large there; nobody has to ask for a condition number.
        real = sk.Estimate.fields

        def fields(estimate, at, density, gap, adjoint, output, size, adjoint_size):
            real(estimate, at, density, gap, adjoint, output, 1e5*size, 1e5*adjoint_size)
        with patch.object(sk.Estimate, 'fields', fields):
            for condition in (False, True):
                fields_, meta = solve('kite3', 1., 'skeleton', condition=condition)
                self.assertEqual(meta['linear_backend'], self.default)
                self.assertTrue(any('dB from norms' in x for x in meta['information']), meta['information'])
                self.assertLess(error_db(fields_, self.reference).max(), 1e-8)

    def test_quality_limit_of_one_polarization(self):
        from ghost_backend.twod.solver import (solve_bistatic_rcs_2d_single_polarization,
                                               solve_monostatic_rcs_2d_single_polarization)
        from benchmark_twod_asymmetric import geometry
        snapshot, directory, frequency, units = geometry('kite3')
        options = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1)
        for run, directions in ((solve_monostatic_rcs_2d_single_polarization, [ANGLES]),
                                (solve_bistatic_rcs_2d_single_polarization, [ANGLES[:2], ANGLES])):
            with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='skeleton'), execution_scope(options, limit_blas=True):
                meta = run(snapshot, [1.], *directions, 'TE', geometry_units=units, material_base_dir=directory,
                           strict_quality_gate=True, quality_thresholds=dict(residual_norm_max=1e-13))['metadata']
            self.assertLess(meta['residual_norm_max'], 1e-13)

    def test_target_out_of_reach(self):
        meta = self.replaced('Estimated error', GHOST_SKELETON_TARGET_DB='1e-13')
        self.assertEqual(evidence_of(meta)['skeleton_attempt']['solves'], 2)

    def test_both_polarizations_from_one_assembly(self):
        from ghost_backend.compressed import hmatrix
        with patch.object(hmatrix, 'build_pair', side_effect=hmatrix.build_pair) as pairs, patch.object(
                hmatrix, 'HMatrixOperator', side_effect=hmatrix.HMatrixOperator) as single:
            _, meta = solve('kite3', 1., 'skeleton', GHOST_SKELETON_TARGET_DB='1e-13', GHOST_HMATRIX_MIN_UNKNOWNS='1')
        self.assertEqual((meta['linear_backend'], pairs.call_count), ('cpu_hmatrix', 1))
        self.assertTrue(all(x.kwargs.get('assemble') is False for x in single.call_args_list))
        self.assertTrue(all(x['compressed']['skeleton_attempt'] and x['compressed']['skeleton_fallback']
                            for x in meta['compressed_factors']))

    def test_unsupported_equation(self):
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        with patch.object(sk.SkeletonSolver, 'solve', side_effect=Unsupported('not described')):
            self.replaced('not described')

    def test_condition_beyond_the_limit(self):
        # The sample may be too large: only the exact number may refuse a job. Limits as pairs are allowed.
        case = scene(SCENES['dielectric'], IMPEDANCES, DIELECTRICS)
        usual = solve(case, 1., 'compressed', degree=3, condition=True, limits=[('residual_norm_max', 1e-5)])[1]
        sampled = solve(case, 1., 'skeleton', degree=3, condition=True)[1]
        self.assertEqual(sampled['linear_backend'], 'cpu_skeleton')
        exact = usual['condition_est_max']
        self.assertGreater(sampled['condition_est_max'], 1.2*exact)
        meta = solve(case, 1., 'skeleton', degree=3, condition=True, strict=True,
                     limits=[('condition_est_max', 1.1*exact)])[1]
        self.assertEqual(meta['linear_backend'], usual['linear_backend'])
        self.assertAlmostEqual(meta['condition_est_max']/exact, 1, 6)
        self.assertTrue(any('Estimated condition number' in x for x in meta['information']), meta['information'])

    def test_memory_error(self):
        # Another operator may need less, and is priced first.
        def fail(fields):
            raise MemoryError('Unable to allocate')
        self.replaced('MemoryError: Unable to allocate', fail)

    def test_memory_of_the_machine(self):
        # Less than the reservation once the process has grown; the interpreter counts once.
        ledger = SimpleNamespace(plan='before', stable=lambda: 1.)
        ledger.limit = lambda hint: .4+max(hint, ledger.plan['process_baseline_bytes']/1024**3)
        self.assertEqual(skeleton_fields.room(ledger), int(.525*1024**3))
        self.assertEqual(skeleton_fields.room(ledger, 2**28), int(.775*1024**3))    # its own arrays are not missing
        self.assertEqual(ledger.plan, 'before')
        ledger.stable = lambda: .3
        self.assertEqual(skeleton_fields.room(ledger), int(.3*1024**3))
        plans, real = [], skeleton_fields.forecast

        def forecast(*args):
            plans.append(real(*args))
            return plans[-1]
        with patch.object(skeleton_fields, 'forecast', forecast):
            solve('kite3', 1., 'skeleton')
            usual = plans[0]
            assembly = []

            def look(solver):
                leaf = solver._leaf
                solver._leaf = lambda c: (assembly.append((solver.workers, get_assembly_threads())), leaf(c))
            change, made = observed(look)
            self.assertEqual(usual['process_baseline_bytes'], skeleton_fields.BASELINE)
            if usual['workers'] > 1:            # a machine with one core has no thread to spare
                with change, patch.object(skeleton_fields, 'room', lambda ledger, grown=0: usual['peak_bytes']-1):
                    _, meta = solve('kite3', 1., 'skeleton')
                self.assertEqual((plans[-1]['workers'], meta['linear_backend']), (usual['workers']-1, 'cpu_skeleton'))
                self.assertEqual([solver.workers for solver in made], [usual['workers']-1])
                self.assertEqual(set(assembly), {(usual['workers']-1, 1)})

    def test_memory_of_tiny_panels(self):
        # A finely faceted nose: all its panels are neighbours, which only the solver finds out.
        a = np.linspace(-np.pi/2, np.pi/2, 501)
        nose = np.column_stack([-.02*np.cos(a), .02*np.sin(a)])
        case = scene([('2 0 0 0 0', np.vstack([nose, [[2, .02], [2, -.02]]])*.299792458)])
        import tracemalloc
        (change, made), plans, real = observed(), [], skeleton_fields.forecast

        def forecast(*args):
            plans.append(real(*args))
            return plans[-1]
        tracemalloc.start()
        try:
            with change, patch.object(skeleton_fields, 'forecast', forecast):
                _, meta = solve(case, 1., 'skeleton', threads=1)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
        joined, kept = made[0].near_load()
        self.assertGreater(joined[0], 200)
        largest = max(plans, key=lambda plan: plan['peak_bytes'])
        self.assertGreater(largest['final_system'], made[0].stats['final'])
        self.assertLess(peak, largest['peak_bytes']-skeleton_fields.BASELINE)
        with patch.object(skeleton_fields, 'room', lambda ledger, grown=0: plans[0]['peak_bytes']):
            _, meta = solve(case, 1., 'skeleton', threads=1)
        self.assertNotEqual(meta['linear_backend'], 'cpu_skeleton')
        self.assertTrue(any('unknowns beside each other' in x for x in meta['information']), meta['information'])

    def test_memory_of_the_search_for_neighbours(self):
        # The limit holds for every degree and kind of body.
        import tracemalloc
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        plain, limits = ('2 -30 0 0 0', box(6., .3, 1., -1.)), []       # many panels with fewer unknowns
        for kind, degree, count, others in (('2 0 0 0 0', 1, 900, []), ('3 0 0 1 0', 3, 250, []), ('3 0 0 1 0', 3, 250, [plain])):
            made, a = [], np.linspace(-np.pi/2, np.pi/2, count)
            nose = np.vstack([np.column_stack([-.02*np.cos(a), .02*np.sin(a)]), [[2, .02], [2, -.02]]])*.299792458

            class Stop(Exception):
                pass

            class Kept(sk.SkeletonSolver):
                def __init__(self, *args, **kwargs):
                    made.append((args, kwargs))
                    raise Stop
            with patch.object(sk, 'SkeletonSolver', Kept), self.assertRaises(Stop):
                solve(scene([(kind, nose), *others], (), DIELECTRICS), 1., 'skeleton', degree=degree)
            (args, kwargs), low, high = made[0], 0, 2**34
            while high > 1.1*low+1000:
                middle = (low+high)//2
                try:
                    sk.SkeletonSolver(*args, **dict(kwargs, space=middle))
                    high = middle
                except Unsupported:
                    low = middle
            tracemalloc.start()
            try:
                before = tracemalloc.get_traced_memory()[0]
                sk.SkeletonSolver(*args, **dict(kwargs, space=high))
                peak = tracemalloc.get_traced_memory()[1]-before
            finally:
                tracemalloc.stop()
            limits.append(high)
            if not others:
                self.assertLess(peak, high+2**23)
        self.assertGreater(limits[2], .8*limits[1])
        # And the list may not take more than the default operator would, however much memory is free.
        spaces, real = [], skeleton_fields.forecast

        def forecast(*args):
            return dict(real(*args), process_geometry_bytes=2**27)
        with patch.object(skeleton_fields, 'SMALL', 0), patch.object(skeleton_fields, 'forecast', forecast):
            for scale in (1, 2):        # the plan of the default operator
                class Kept(sk.SkeletonSolver):
                    def __init__(self, *args, **kwargs):
                        spaces.append(kwargs['space'])
                        raise Stop

                def planned(ledger, *args, first=skeleton_fields.SharedSolve._attempt, **kwargs):
                    from ghost_backend.execution.memory_budget import current
                    current().plan['alternative_peak_bytes'] = 2**27+scale*2**20
                    return first(ledger, *args, **kwargs)
                with patch.object(sk, 'SkeletonSolver', Kept), patch.object(
                        skeleton_fields.SharedSolve, '_attempt', planned), self.assertRaises(Stop):
                    solve('kite3', 1., 'skeleton')
        self.assertEqual(spaces, [2**20, 2**21])

    def test_memory_of_crowded_scenes(self):
        # Plates and layers side by side: many functionals for few unknowns. Two noses share their near unknowns.
        import tracemalloc
        w = .299792458
        plates = scene([('2 0 0 0 0', box(w, .02*w, 0, .06*w*i)) for i in range(6)])
        layers = scene([('3 0 0 1 0', box(1.3*w, .6*w))]+[('5 0 0 %d %d' % (i, i+1), box((1.3-.1*i)*w, (.6-.1*i)*w)) for i in (1, 2)]
                       + [('4 0 0 3 0', box(w, .3*w))], (), ['1 4 -.2 1 0', '2 2.5 -.04 1.3 -.02', '3 3 -.1 1 0'])
        a = np.linspace(-np.pi/2, np.pi/2, 151)
        nose = np.vstack([np.column_stack([-.02*np.cos(a), .02*np.sin(a)]), [[1, .02], [1, -.02]]])*w
        noses = scene([('2 0 0 0 0', nose), ('2 0 0 0 0', nose[::-1]*[1, -1]+[0, .045*w])])
        for case in (plates, layers, noses):
            plans, real, sizes = [], skeleton_fields.forecast, {}

            def forecast(*args):
                plans.append(real(*args))
                return plans[-1]

            def change(solver):
                def watch(level, size):
                    if level is not None:
                        sizes[level] = max(size, sizes.get(level, 0))
                    before(level, size)
                enter = solver.reduce

                def reduce():
                    nonlocal before
                    before, solver.watch = solver.watch, watch
                    return enter()
                before, solver.reduce = None, reduce
            tracemalloc.start()
            try:
                with observed(change)[0], patch.object(skeleton_fields, 'forecast', forecast):
                    _, meta = solve(case, 1., 'skeleton', threads=1)
                peak = tracemalloc.get_traced_memory()[1]
            finally:
                tracemalloc.stop()
            self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
            self.assertLess(peak, max(plan['peak_bytes'] for plan in plans)-skeleton_fields.BASELINE)
            first = plans[0]['final_system'] if case is not noses else plans[1]['final_system']
            self.assertTrue(.5 < first/sizes[0] < 2, (first, sizes))

    def test_memory_of_sizes_beyond_the_model(self):
        # Every merge and leaf is priced before it is made; threads wait, or the default operator takes over.
        real, eliminate, lock = skeleton_fields.forecast, sk.eliminate, threading.Lock()
        with patch.object(skeleton_fields, 'foreseen', lambda *args: [20]*4), patch.object(skeleton_fields, 'LEAF', 0):
            need = {}
            for threads, room in ((1, np.inf), (3, np.inf), (3, 'one'), (3, 'less'), (1, 'less')):
                plans, busy, crowd, after = [], [0], [], []
                bytes_ = room if room == np.inf else need[1]+2**20 if room == 'one' else (need[0]+need[1])//2

                def forecast(*args):
                    plans.append(real(*args))
                    return plans[-1]

                def counted(*args, **kwargs):
                    with lock:
                        busy[0] += 1
                        crowd.append(busy[0] <= max(made[-1].workers, 1))
                    time.sleep(.03)
                    try:
                        return eliminate(*args, **kwargs)
                    finally:
                        with lock:
                            busy[0] -= 1

                def change(solver):
                    enter = solver.reduce

                    def reduce():
                        watch, refused = solver.watch, []

                        def look(level, size):
                            before = bool(refused)
                            try:
                                watch(level, size)
                                after.append(not before)
                            except Exception:
                                refused.append(1)
                                raise
                        solver.watch = look
                        return enter()
                    solver.reduce = reduce
                change, made = observed(change)
                with change, patch.object(skeleton_fields, 'forecast', forecast), patch.object(
                        skeleton_fields, 'room', lambda ledger, grown=0: bytes_), patch.object(sk, 'eliminate', counted):
                    fields, meta = solve('kite3', 1., 'skeleton', threads=threads)
                self.assertLess(error_db(fields, self.reference).max(), 1e-6)
                self.assertTrue(all(crowd) and all(after))      # nothing starts after a refusal
                if room == 'less':
                    self.assertEqual(meta['linear_backend'], self.default)
                    self.assertTrue(any('functionals' in x for x in meta['information']), meta['information'])
                    continue
                self.assertEqual(meta['linear_backend'], 'cpu_skeleton')
                self.assertGreaterEqual(max(plan['final_system'] for plan in plans), made[0].stats['final'])
                self.assertGreater(max(plan['peak_bytes'] for plan in plans), plans[0]['peak_bytes'])
                self.assertEqual(made[0].workers, 3 if (threads, room) == (3, np.inf) else 1)
                if threads == 1:
                    need = [plans[0]['peak_bytes'], max(plan['peak_bytes'] for plan in plans)]

    def test_threads_are_not_worth_more_than_the_default_operator(self):
        # Sizes beyond the plan: the solve goes on with fewer threads once its plan exceeds that of the default operator.
        before = skeleton_fields.Admission.__init__
        for generous in (False, True):
            limits, (change, made) = [], observed()

            def admit(self, *args):
                from ghost_backend.execution.memory_budget import current
                if not generous and not limits:
                    current().plan['alternative_peak_bytes'] = current().plan['peak_bytes']+2**20
                before(self, *args)
                limits.append(self.alternative)
            with change, patch.multiple(skeleton_fields, foreseen=lambda *args: [20]*4, LEAF=0, SMALL=2**60 if generous else 0), \
                    patch.object(skeleton_fields.Admission, '__init__', admit):
                solve('kite3', 1., 'skeleton', threads=3, GHOST_SKELETON_TARGET_DB='1e-13')
            self.assertEqual(made[0].workers, 3 if generous else 1)
            self.assertEqual(limits, 2*limits[:1])          # a repeated solve knows it as well

    def test_solvers_do_not_outlive_their_use(self):
        # Neither served solves nor failed ones hold memory when the next solver or the default operator starts.
        # (Where the allocator gives back pages, that collects as well.)
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        from ghost_backend.execution import memory
        price, readmit = skeleton_fields.Admission.price, skeleton_fields.readmit

        def refuse(self, near=0, cap=np.inf):
            if self.threads:
                raise Unsupported('refused in the middle')
            return price(self, near, cap)
        for frequency, threads, starts, change, environment in (
                ([1., 1.1, 1.2], 3, 3, price, {}), (1., 3, 4, price, dict(GHOST_SKELETON_TARGET_DB='1e-13')),
                (1., 1, 3, refuse, {}), (1., 3, 3, refuse, {})):
            solvers, alive = [], []

            def look():
                alive.append(sum(x() is not None for x in solvers))

            class Watched(sk.SkeletonSolver):
                def __init__(self, *args, **kwargs):
                    look()
                    super().__init__(*args, **kwargs)
                    solvers.append(weakref.ref(self))

            def admit(reason):
                look()
                readmit(reason)
            sizes = {} if change is price else dict(foreseen=lambda *args: [20]*4, LEAF=0)
            gc.collect()
            gc.disable()
            try:
                with patch.object(sk, 'SkeletonSolver', Watched), patch.object(skeleton_fields.Admission, 'price', change), \
                        patch.object(memory, 'release_free_heap', lambda: None), patch.multiple(skeleton_fields, readmit=admit, **sizes):
                    solve('kite3', frequency, 'skeleton', threads=threads, **environment)
            finally:
                gc.enable()
            self.assertEqual(alive, [0]*starts)

    def test_what_is_announced(self):
        # Every leaf, and every merge with its level and the sizes of both clusters.
        import tracemalloc
        seen, leaves, merges = [], [], []

        def change(solver):
            leaf, parent, enter = solver._leaf, solver._parent, solver.reduce

            def joined(c):
                merges.append((int(solver.tree.level[c]), sum(sum(solver.sizes(x[c])) for x in (solver.tree.left, solver.tree.right))))
                parent(c)

            def measured(c):
                count = len(seen)
                tracemalloc.start()
                try:
                    leaf(c)
                    leaves.append((tracemalloc.get_traced_memory()[1], max(x for _, x in seen[count:])))
                finally:
                    tracemalloc.stop()

            def reduce():
                watch = solver.watch
                solver.watch = lambda level, size: (seen.append((level, size)), watch(level, size))
                return enter()
            solver._leaf, solver._parent, solver.reduce = measured, joined, reduce
        change, made = observed(change)
        with change:
            solve('kite3', 1., 'skeleton', degree=2, threads=1)
        self.assertEqual([x for x in seen if x[0] is not None], merges+[(0, made[0].stats['final'])])
        self.assertEqual(sorted({level for level, _ in merges}), list(range(1, made[0].tree.level.max())))
        self.assertEqual(len(leaves), np.sum(made[0].tree.left < 0))
        for used, announced in leaves:
            self.assertLess(used, 1.1*announced)

    def test_memory_of_a_repeated_solve(self):
        real, plans = skeleton_fields.forecast, []

        def forecast(*args):
            plans.append(real(*args))
            return plans[-1]
        change, made = observed()
        with change, patch.object(skeleton_fields, 'forecast', forecast):
            solve('kite3', 1., 'skeleton', GHOST_SKELETON_TARGET_DB='1e-13')
        self.assertEqual(len(made), 2)
        largest = max(plan['final_system'] for plan in plans)
        self.assertGreater(largest, 1.2*plans[0]['final_system'])
        self.assertGreater(largest, made[1].stats['final'])

    def test_growth_and_sizes_are_passed_on(self):
        # What the solver itself has taken is not missing, and a repeated solve starts from the sizes met before.
        from ghost_backend.execution import memory_budget
        grown, made, real, usage, rss = [], [], skeleton_fields.room, memory_budget.process_memory, [2**27]

        def memory():
            rss[0] += 2**20
            return (rss[0], *usage()[1:])

        class Admission(skeleton_fields.Admission):
            def __init__(self, solver, sizes=(), growth=1.):
                super().__init__(solver, sizes, growth)
                made.append((list(sizes), self))

        def room(ledger, growth=0):
            grown.append(growth)
            return real(ledger, growth)
        with patch.object(skeleton_fields, 'room', room), patch.object(skeleton_fields, 'Admission', Admission), patch.object(
                memory_budget, 'process_memory', memory), patch.object(skeleton_fields, 'foreseen', lambda *args: [20]*4):
            solve('kite3', 1., 'skeleton', GHOST_SKELETON_TARGET_DB='1e-13')
        self.assertGreater(max(grown), 2**20)
        self.assertEqual(made[1][0], made[0][1].joined)
        self.assertGreater(min(made[1][0][:2]), 100)

    def test_memory_admission(self):
        from ghost_backend.compressed.skeleton_functionals import Unsupported
        with execution_scope(dict(factorization='compressed'), memory_budget_gib=.15):
            with self.assertRaisesRegex(MemoryError, 'safe allocation limit is 0.15 GiB'):
                solve('kite3', 1., 'skeleton')
        # The default operator is priced again before it takes over.
        plans = []
        real = skeleton_fields.readmit

        def readmit(reason):
            real(reason)
            from ghost_backend.execution.memory_budget import current
            plans.append(current().plan['model'])
        with patch.object(skeleton_fields, 'readmit', readmit), patch.object(
                sk.SkeletonSolver, 'solve', side_effect=Unsupported('not described')):
            _, meta = solve('kite3', 1., 'skeleton')
        self.assertTrue(plans and skeleton_fields.MODEL not in plans, plans)
        from ghost_backend.execution.memory_budget import MemoryBudget
        require = MemoryBudget.require

        def refuse(ledger, total, context):
            if 'The default operator' in context:
                raise MemoryError('refused: '+context)
            return require(ledger, total, context)
        # Refused in the middle of a solve, and before anything is built.
        from ghost_backend.compressed import skeleton_functionals
        for place, name in ((sk.SkeletonSolver, 'solve'), (skeleton_functionals, 'media_of')):
            with patch.object(MemoryBudget, 'require', refuse), patch.object(place, name, side_effect=Unsupported('not described')):
                with self.assertRaisesRegex(MemoryError, r'refused: .*not described\. The default operator in place'):
                    solve('kite3', 1., 'skeleton')

    def test_plan_counts_relations_that_wait(self):
        # Several levels of about one size: those above hold theirs while the last leaves are made.
        plan = lambda **storage: skeleton_fields.forecast(5000, 10000, 361, 256, 1, dict(
            skeleton_storage=storage, basis_width=2), 0)['peak_bytes']
        wide, last = [1000]+[2000]*6, [1000]*6+[2000]
        self.assertGreater(plan(joined=wide)-plan(joined=last), 16*.5*4*2000**2)
        self.assertEqual(plan(joined=wide, kept=2**30)-plan(joined=wide), 2**30)
        self.assertGreater(plan(joined=wide, threads=4)-plan(joined=wide), 16*2000**2)      # begun by more threads

    def test_plans_that_do_not_fit(self):
        # First fewer threads, then the default operator, before a job is refused.
        resources = dict(skeleton_storage=dict(joined=[2000, 1500, 1200, 900]), basis_width=2)

        def plan(reservation, threads=8, batch=256, count=361):
            return skeleton_fields.forecast(5000, 10000, count, batch, threads, resources, reservation)
        free, one = plan(np.inf), plan(0)
        self.assertEqual((free['workers'], one['workers']), (8, 1))
        middle = plan((free['peak_bytes']+one['peak_bytes'])/2)
        self.assertTrue(1 < middle['workers'] < 8)
        self.assertGreater(one['peak_bytes'], 16*4.5*2000**2)
        self.assertGreater(one['peak_bytes'], plan(0, batch=1)['peak_bytes'])
        self.assertEqual(one['peak_bytes']-plan(0, count=256)['peak_bytes'], 4096*(361-256))
        # A default operator that needs less, or that alone fits a small reservation.
        for needed, small, room in ((2**60, skeleton_fields.SMALL, 2**62), (2**29, 2**40, 2**28)):
            with patch.object(skeleton_fields, 'forecast', lambda *args: dict(one, peak_bytes=needed)), patch.object(
                    skeleton_fields, 'SMALL', small), patch.object(skeleton_fields, 'room', lambda ledger, grown=0: room):
                fields, meta = solve('kite3', 1., 'skeleton')
            self.assertEqual(meta['linear_backend'], self.default)
            self.assertLess(error_db(fields, self.reference).max(), 1e-8)
            self.assertTrue(any('The skeleton solver needs' in x for x in meta['information']), meta['information'])
        # Not in earnest below that size.
        plans = []

        def forecast(*args):
            plans.append((args[-1], real(*args)))
            return plans[-1][1]
        real = skeleton_fields.forecast
        for small in (0, 2**40):
            with patch.object(skeleton_fields, 'forecast', forecast), patch.object(skeleton_fields, 'SMALL', small):
                solve('kite3', 1., 'skeleton')
        self.assertLess(plans[0][0], 2**30)
        self.assertGreater(plans[-1][0], 2**30)

    def test_checkpoints_know_the_solver(self):
        from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
        from ghost_backend.twod.checkpoints import input_identity
        arguments = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(scene(SCENES['conductor']))),
                         frequencies_ghz=[1.])
        names = []
        for setting in ({}, dict(GHOST_COMPRESSED_FORMAT='skeleton'),
                        dict(GHOST_COMPRESSED_FORMAT='skeleton', GHOST_SKELETON_TOLERANCE='1e-6')):
            with patch.dict(os.environ, setting):
                names.append([input_identity(arguments, options, 'double', False)
                              for options in ({}, dict(factorization='automatic'), dict(factorization='dense'))])
        for same, column in zip((3, 3, 1), zip(*names)):        # a dense run never uses it
            self.assertEqual(len(set(column)), same)

    def test_sweep_drivers_know_the_solver(self):
        from ghost_backend.execution.provenance import runtime_environment_payload
        self.assertNotIn('skeleton_solver', runtime_environment_payload())
        with patch.dict(os.environ, GHOST_COMPRESSED_FORMAT='skeleton', GHOST_SKELETON_TOLERANCE='1e-6'):
            for factorization in ('dense', 'compressed', 'automatic', 'adaptive'):
                with execution_scope(dict(factorization=factorization)):
                    self.assertEqual(runtime_environment_payload().get('skeleton_solver'),
                                     None if factorization == 'dense' else [1e-6, 1e-4])


if __name__ == '__main__':
    unittest.main()
