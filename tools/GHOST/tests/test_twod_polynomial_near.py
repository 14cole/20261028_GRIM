"""Regression checks for near-field integration on polynomial panels."""
from types import SimpleNamespace
import unittest

import numpy as np

from ghost_backend.twod import operators as op
from ghost_backend.twod import polynomial_quadrature as pq


def panel(index, start, end, degree=3):
    a, b = np.asarray(start, float), np.asarray(end, float)
    v = b-a
    length = np.linalg.norm(v)
    return SimpleNamespace(
        panel_index=index, p0=a, p1=b, length=length,
        normal=np.array([-v[1], v[0]]) / length,
        node_ids=tuple(4*index+i for i in range(degree+1)))


def chunk(o, s, k, *, derivative=True, order=20, intervals=((0., 1.), (0., 1.)),
          nodes=None, table=None):
    task = pq._Task(0, 0, 0, intervals)
    pq._classify(task, o, s)
    return pq._evaluate_chunk([task], [(o, s)], k, derivative, order, task.kind,
                              task.shared, nodes=nodes, table=table)[0]


class PolynomialNearTests(unittest.TestCase):
    def test_self_matches_full_duffy_rule(self):
        # Supplying nodes explicitly exercises the unshortened rule.
        o = panel(0, (10., -10.), (10.003, -10.009))
        for order in (20, 36, 72):
            nodes = pq._nodes(order, True)
            snapshot = [q.copy() for q in nodes]
            for k in (45., 31.-3j):
                table = pq._kernel_table(k.real, k.imag, .02) if k.imag else None
                for interval in ((0.,1.), (.25,.75)):
                    args = dict(order=order, intervals=(interval, interval), table=table)
                    actual = chunk(o, o, k, **args)
                    expected = chunk(o, o, k, nodes=nodes, **args)
                    np.testing.assert_array_equal(actual, expected)
                    self.assertTrue(np.isfinite(actual).all())
                    self.assertFalse(np.any(actual[1]))
            for current, saved in zip(nodes, snapshot):
                np.testing.assert_array_equal(current, saved)

    def test_nodal_values_match_direct_quadrature(self):
        # Compare with the independent, unbatched nodal integration.
        a, b = (.23, -.71), (.235, -.705)
        for degree in (2, 3):
            o = panel(0, a, b, degree)
            for s in (o, panel(1, a, (.228, -.706), degree),
                      panel(2, (.244, -.698), b, degree),
                      panel(3, (.238, -.708), (.243, -.712), degree),
                      panel(4, a, (.235, -.7048), degree)):
                for derivative in (True, False):
                    k = 8. - .2j
                    moments = chunk(o, s, k, order=20, derivative=derivative)
                    direct = pq.block(o, s, k, derivative, order=20)
                    for actual, ref in zip(pq._project(moments, o, s), direct):
                        scale = max(np.max(abs(ref)), o.length*s.length)
                        np.testing.assert_allclose(actual, ref, rtol=0., atol=5e-10*scale)

    def test_moment_rows_are_independent_of_chunk_boundaries(self):
        # Exercise full, partial, and repeated input groups in both channels.
        rng = np.random.default_rng(602)
        n = 2*pq._MOMENT_GEMM_ROWS+1
        x, y, _ = pq._nodes(9, False)
        z = rng.normal(size=(2, n, len(x), 2)).view(complex)[...,0]
        before = z.copy()

        def project(subset):
            count = len(z[0,subset])
            return pq._monomial_moments(z[:, subset], x, y, np.zeros(count),
                                        np.ones(count), np.zeros(count), np.ones(count))

        full = project(slice(None))
        for cut in (1, 63, 64, 65, 127, 128):
            split = np.concatenate((project(slice(None,cut)), project(slice(cut,None))))
            np.testing.assert_array_equal(split, full)
        np.testing.assert_array_equal(z, before)
        for channel in (0, 1):
            for i,j in ((0,0), (1,2), (3,3)):
                expected = np.sum(z[channel] * (x**i * y**j), axis=1)
                np.testing.assert_allclose(full[:,channel,i,j], expected, rtol=1e-13,atol=1e-13)

    def test_box_normals_and_channel_selection(self):
        o = panel(0, (.02, -.03), (.04, -.06))
        s = panel(1, (.05, .01), (.01, .02))
        for derivative in (True,False):
            for k in (17., 13.-.42j):
                expected = pq.block(o, s, k, derivative, order=16)
                for want_s, want_k in ((True,True), (False,True), (True,False)):
                    moment = op._box_monomial_moments([o], [s], k, derivative, 16, want_s, want_k)[0]
                    for which, (actual, want) in enumerate(zip(pq._project(moment,o,s), (want_s,want_k))):
                        if want:
                            np.testing.assert_allclose(actual, expected[which], rtol=2e-10, atol=5e-15)
                        else:
                            self.assertFalse(np.any(actual))

    def test_intersection_check_survives_vectorization(self):
        o = panel(0, (0.,0.), (0.,1.))
        s = panel(1, (.2,.2), (.2,1.2))
        # These points are the same by construction. Force a regular rule
        # to verify that a zero separation is never passed to the kernel.
        s.p0 = o.p0.copy()
        s.p1 = o.p1.copy()
        task = pq._Task(0, 0, 0, ((0.,1.),(0.,1.)))
        with self.assertRaisesRegex(ValueError, 'intersecting'):
            pq._evaluate_chunk([task], [(o,s)], 4., True, 20, 'regular', None)


if __name__ == '__main__':
    unittest.main()
