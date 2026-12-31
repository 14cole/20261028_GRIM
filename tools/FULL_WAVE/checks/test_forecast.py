"""Changes of scale, solver and control settings in the time estimate."""
import unittest
from fullwave.forecast import surface_seconds,prefer_axial,effective_size
from fullwave.solver import cost


class Forecast(unittest.TestCase):
    def test_switch(self):
        from fullwave.solver import Options
        leaf = Options().leaf_size
        spans = [1.,9.,2.]
        self.assertEqual(effective_size([5000,10000]),9000)
        for sizes,answer in (([5999],False),([6000],True),([4000]*5,False),
                             ([6000,5500,11000,5000,5000],True)):
            self.assertIs(prefer_axial(sizes,spans,(0,2),(),leaf),answer)
        self.assertFalse(prefer_axial([7000],spans,(),(),4096))
        self.assertFalse(prefer_axial([7000],spans,(1,),(),leaf))
        self.assertFalse(prefer_axial([7000],spans,(),(1,2),leaf))
        self.assertFalse(prefer_axial([7000],[1.,5.,2.],(),(),leaf))

    def test_automatic_plan(self):
        import numpy as np
        from fullwave import solve
        from .crossover import geometry
        t = geometry('offset')
        def search(**kw):
            return solve(t,[2.7],np.arange(360.),[13.],options=kw,plan=True,progress=None)[0]
        auto = search()
        self.assertEqual(auto['algorithm'],'axial')
        dense = search(algorithm='dense')
        self.assertEqual(dense['algorithm'],'dense')
        self.assertEqual(dense['sizes'],auto['sizes'])
        self.assertLess(auto['estimated_bytes'],dense['estimated_bytes'])
        self.assertEqual(search(precision='double')['algorithm'],'dense')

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
