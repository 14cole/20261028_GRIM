"""Changes of scale, solver and control settings in the time estimate."""
import unittest
from fullwave.forecast import surface_seconds
from fullwave.solver import cost


class Forecast(unittest.TestCase):
    def test_trends(self):
        kwargs = dict(size=8000,rows=4000,sizes=[4000,4000],looks=100,threads=4,high=False)
        base = surface_seconds(**kwargs)
        self.assertEqual(cost(**kwargs)[1],base)
        for replace in (dict(threads=1),dict(looks=101),dict(high=True),dict(rows=4001),
                        dict(precision='double'),dict(media=2)):
            self.assertGreater(surface_seconds(**(kwargs|replace)),base)
        self.assertEqual(surface_seconds(**(kwargs|dict(threads=8))),base)
        large = dict(kwargs,size=64000,rows=32000,sizes=[32000,32000])
        for alg in ('hierarchical','axial','symmetric'):
            self.assertLess(surface_seconds(**large,algorithm=alg),surface_seconds(**large))


if __name__=='__main__':
    unittest.main()
