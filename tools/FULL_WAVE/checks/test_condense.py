"""Projection in a right-coordinate system must retain every original column."""
import unittest
import numpy as np
from .condense import MODES,Rectangle,metric,compare


def sample(reverse,duplicate,scale,dtype=np.complex64):
    rng = np.random.default_rng(1883)
    def values(m,n):
        return (rng.standard_normal((m,n))+1j*rng.standard_normal((m,n)))/m**.5
    m,f,k = 184,416,42
    u = values(m,31)
    b = u@values(31,k)
    right = values(k,f)
    if duplicate:
        right[4:] = values(k-4,4)@right[:4]
    if scale:
        shift = np.geomspace(.001,1000,k)
        b *= shift
        right /= shift[:,None]
    near = u@values(31,115)
    return Rectangle(near.astype(dtype),b,right,not reverse)


class Condense(unittest.TestCase):
    def test_gram(self):
        for duplicate in (True,False):
            value = sample(False,duplicate,False)
            g = metric(value.right,None)
            r = value.right@value.right.conj().T
            self.assertLess(np.linalg.norm(g@g.conj().T-r)/np.linalg.norm(r),1.e-10)
            self.assertLess(np.linalg.norm(np.linalg.solve(g,value.right),ord=2),1.+1.e-11)

    def test_orders(self):
        for above,duplicate,scale in [(False,True,False),(True,False,False),
                                      (False,False,True),(True,True,True)]:
            a = sample(not above,duplicate,scale)
            exact = a.expanded()
            for mode in MODES:
                with self.subTest(above=above,duplicate=duplicate,scale=scale,mode=mode):
                    q,v,record = a.trial(mode,3.e-5,batch=40)
                    self.assertLessEqual(record['internal'],.45*3.e-5)
                    self.assertLess(compare(exact,q,v),1.5e-5)
                    self.assertIsNone(a.trial(mode,3.e-5,limit=4))

    def test_cancel(self):
        a = sample(False,False,False)
        for mode in MODES:
            with self.assertRaises(InterruptedError):
                a.trial(mode,3.e-5,lambda:True)
