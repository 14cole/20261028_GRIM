"""Spot checks on unreduced physical rows and mandatory exact retries."""
from collections import Counter
from itertools import product
import unittest

import numpy as np

from fullwave import direct
from fullwave.boundary import surface_system
from fullwave.materials import C0
from fullwave.symmetry import detect
from fullwave.topology import index,orient
from .operator_band import knots,combine,spot,Sweep,Anchor


def example(f):
    m = index([np.diag([.09,.08,.06])*sign for sign in product((-1.,1.),repeat=3)])
    orient(m)
    return surface_system(m,detect(m),f*2.e9*np.pi/C0,'pec',np.zeros(1),.03,False)


class Interpolation(unittest.TestCase):
    def test_regular_part(self):
        g = np.linspace(.78,.91,41)
        nodes,other,coef = knots(g,6)
        def exact(f):
            return np.array([[1./f,2.+3j*f],[f**4,1.e-4j/f+2.*f**3]])
        a = [exact(g[i]) for i in nodes]
        for j,i in enumerate(other):
            np.testing.assert_allclose(combine(a,coef[j]),exact(g[i]),atol=2.e-14)
        with self.assertRaises(InterruptedError):
            combine(a,coef[0],lambda:True)
        with self.assertRaises(ValueError):
            knots(np.ones(8),5)

    def test_physical_projection(self):
        op,_,_,blocks = example(.62)
        self.assertGreater(len(blocks),1)
        full = direct.assemble(op,blocks,1,None,direct.Stats())
        test,count = spot(op,blocks,1,None,np.random.default_rng(84),1)
        self.assertLess(count,op.size)
        for matrix,(rows,exact) in zip(full,test,strict=True):
            np.testing.assert_allclose(exact,matrix[rows],atol=2.e-14)

    def test_operator_and_current_restart(self):
        f = np.linspace(.63,.70,7)
        stats = direct.Stats()
        for case in ['normal','bad_matrix','bad_current']:
            s = Sweep(f,4,threshold=.01)
            for i in s.nodes:
                op,_,_,blocks = example(f[i])
                s.assemble(op,blocks,1,None,stats)
            k = s.order[len(s.nodes)]
            op,_,_,blocks = example(f[k])
            if case=='bad_matrix':
                s.basis[s.nodes[0]][0][:] = 1.e7
            matrices = s.assemble(op,blocks,1,None,stats)
            if case=='bad_current':
                matrices[0] *= 2
            a = matrices[0]
            b = np.ones((len(a),3),complex)
            x = s.solve(a,b,stats)
            ref = direct.assemble(op,blocks,1,None,stats)[0]
            self.assertLess(np.linalg.norm(ref@x-b),1.e-5 if case=='normal' else 1.e-10)
            self.assertEqual(s.log['matrix_reject'],int(case=='bad_matrix'))
            self.assertEqual(s.log['current_reject'],int(case=='bad_current'))
            op.t[1,1] += .01
            with self.assertRaisesRegex(ValueError,'basis'):
                s.assemble(op,blocks,1,None,stats)
        with self.assertRaisesRegex(ValueError,'memory'):
            Sweep(f,4,capacity=1).validate(op,blocks)

    def test_anchor(self):
        factor = Anchor(5)
        s = direct.Stats()
        log = Counter()
        b = np.arange(12.).reshape(4,3).astype(complex)
        for v in (1.,1.001,3.8):
            x = factor.solve(v*np.eye(4,dtype=complex),b,s,None,log)
            np.testing.assert_allclose(x,b/v,rtol=1.e-8)
        self.assertEqual(log['accepted'],1)
        self.assertEqual(log['rebuilds'],1)


if __name__=='__main__':
    unittest.main()
