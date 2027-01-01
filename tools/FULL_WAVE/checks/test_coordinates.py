"""Stress short coordinates before using them on large physical strips."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix,eye,hstack

from fullwave import coordinates as right
from fullwave.hierarchy import Budget,Settings


def samples(m=180,h=65,p=32,f=700):
    rng = np.random.default_rng(5718)
    def z(*shape):
        return rng.normal(size=shape)+1j*rng.normal(size=shape)
    # A short-range part with nontrivial decay and a shared two-current
    # far part. Leave the last two far rows linearly dependent.
    a = z(m,63)*np.geomspace(1.,1.e-7,63)
    x = (a@z(63,h)).astype('complex64')
    l,r = z(m,p),z(p,f)
    r[-2:] = r[:2]
    return x,l,r


class Coordinates(TestCase):
    def test_direct_error(self):
        for above in [True,False]:
            for tol in [5.e-6,3.e-5,1.e-4]:
                with self.subTest(above=above,tol=tol):
                    a,l,r = samples()
                    full = np.hstack([a,l@r] if above else [l@r,a])
                    parts = right.reduce(a,l,r,above,tol,132,32,None)
                    self.assertIsNotNone(parts)
                    q,v,est,test = parts
                    x = q.astype(complex)@v.astype(complex)
                    err = np.linalg.norm(x-full)/np.linalg.norm(full)
                    self.assertLess(err,.5*tol)
                    self.assertLessEqual(est,.5*tol)
                    self.assertLessEqual(test,.65*tol)

    def test_rejections(self):
        a,l,r = samples()
        self.assertIsNone(right.reduce(a,l,r,True,1.e-5,3,32,None))
        self.assertIsNone(right.reduce(a,l,r*0.,True,1.e-5,132,32,None))
        with self.assertRaises(InterruptedError):
            right.reduce(a,l,r,True,1.e-5,132,32,lambda:True)
        with patch.object(right,'project_lift',return_value=(1.e20,1.)):
            self.assertIsNone(right.reduce(a,l,r,True,1.e-5,132,32,None))

    def test_memory_and_sketch(self):
        m,h,p,f = 164,65,30,2051
        a,l,r = samples(m,h,p,f)
        cfg = Settings(np.complex64,3.e-5,320,32,Budget(80000000),None)
        probe = np.full(m,-1)
        probe[:4] = np.arange(4)
        jj = np.arange(m)
        picker = hstack([csr_matrix((f,h)),eye(f)],format='csr')
        target = SimpleNamespace(cfg=cfg,m=m,cols=np.array([0,h,h+f]),data=a,threads=1,
             sketch=eye(4,m,format='csr',dtype=complex),
             h=SimpleNamespace(sketch=np.zeros((4,h+f),complex)),
             transforms=[(jj,jj,np.ones(m),probe,picker)])
        clean = target.h.sketch.copy()
        verify = r[:4]*3.
        log = right.statistics()
        args = target,(0,1),(1,2),np.arange(f),l,np.vstack((r,verify)),log
        cfg.budget.limit = 100
        self.assertIsNone(right.attempt(*args))
        self.assertEqual(log['memory_skips'],1)
        cfg.budget.limit = 80000000
        with patch.object(right,'project_lift',return_value=(1.e20,1.)):
            self.assertIsNone(right.attempt(*args))
            self.assertEqual(log['declined'],1)
            self.assertEqual(cfg.budget.bytes,0)
            np.testing.assert_array_equal(target.h.sketch,clean)
        piece = right.attempt(*args)
        self.assertIsNotNone(piece)
        self.assertEqual(log['accepted'],1)
        np.testing.assert_array_equal(target.h.sketch[:,h:],verify)
        original = np.hstack([a,l@r])
        diff = piece.q.astype(complex)@piece.v.astype(complex)-original
        self.assertLess(np.linalg.norm(diff)/np.linalg.norm(original),.5*cfg.tolerance)
        self.assertEqual(cfg.budget.bytes,piece.ram)
