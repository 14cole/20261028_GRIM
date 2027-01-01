"""Geometric checks for an experimental projected meridian break."""
import unittest
import numpy as np
from fullwave.cyclic import Profile
from .wedge import align


class WedgeTests(unittest.TestCase):
    def setUp(self):
        self.p = Profile(np.zeros(3), 2, 72, 0.,
                         np.array([[0.,0.],[1.,0.],[1.,.02],[.75,.02],[.75,.025],[.99,.02]]),
                         [(0,1,0),(2,3,1),(4,5,1)], 0.)

    def test_preserve_lines_and_labels(self):
        for surround, count in ((False,1), (True,3)):
            q = align(self.p, .1, surround=surround)
            self.assertEqual(len(q.points)-len(self.p.points), count)
            np.testing.assert_array_equal(q.points[:6], self.p.points)
            chain = q.strips[:count+1]
            self.assertEqual(chain[0][0], 0)
            self.assertEqual(chain[-1][1], 1)
            self.assertTrue(all(x[1] == y[0] for x, y in zip(chain, chain[1:])))
            self.assertEqual(q.strips[count+1:], self.p.strips[1:])
            for i,j,key in chain:
                self.assertEqual(key, 0)
                self.assertEqual(q.points[i,1], 0.)
                self.assertGreater(q.points[j,0] - q.points[i,0], 0.)
            self.assertIn(.75, q.points[6:,0])

    def test_far_and_cancel(self):
        self.assertEqual(align(self.p, .01).strips, self.p.strips)
        with self.assertRaises(InterruptedError):
            align(self.p, .1, lambda:True)


if __name__ == '__main__':
    unittest.main()
