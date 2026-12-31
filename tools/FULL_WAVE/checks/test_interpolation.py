"""Independent full-stack checks of the optional wide-strip approximation."""
import unittest
from unittest.mock import patch

import numpy as np

from fullwave.hierarchy import Budget,Settings,Piece,combine
from fullwave.interpolation import dimensions,interpolate,workspace


def example(dtype=np.complex64):
    rng = np.random.default_rng(9273)
    def draw(m,n):
        return rng.normal(size=(m,n))+1j*rng.normal(size=(m,n))
    # Concentrate energy at either end of the source interval.
    z = draw(219,37)@draw(37,2048)
    z[:,:38] += draw(219,38)*2.
    z[:,-17:] += draw(219,17)*8.
    return np.array(z,dtype=dtype,order='F')


class Interpolation(unittest.TestCase):
    def test_lift(self):
        for dtype,tol in ((np.complex64,4.5e-6),(np.complex128,2.e-10)):
            a = example(dtype)
            saved = a.copy()
            result = interpolate(a,tol,130,None)
            self.assertIsNotNone(result)
            u,v,bound = result
            self.assertLessEqual(bound,tol)
            self.assertLess(np.linalg.norm(a-u@v)/np.linalg.norm(a),tol)
            self.assertEqual(len(v),92)
            np.testing.assert_array_equal(a,saved)
            np.testing.assert_allclose(u.conj().T@u,np.eye(len(v)),atol=tol)

    def test_refusal(self):
        a = example()
        saved = a.copy()
        self.assertIsNone(interpolate(a,1.e-6,38,None))
        self.assertIsNone(interpolate(a*0.,1.e-6,130,None))
        # A misleading sketch must not cause acceptance of an untested
        # direction. Give the pilot an unrelated rank-one input.
        def misleading(x,width):
            return np.ones((width,len(x)),complex)
        with patch('fullwave.interpolation._sample',misleading):
            self.assertIsNone(interpolate(a,1.e-6,130,None))
        np.testing.assert_array_equal(a,saved)
        with self.assertRaises(InterruptedError):
            interpolate(a,1.e-6,130,lambda:True)

    def test_combine(self):
        a = example(np.complex128)
        count = 5
        settings = Settings(a.dtype,1.e-5,128,96,Budget(100_000_000),None)
        def inputs():
            return [Piece(None,settings.store(v.copy())) for v in np.array_split(a,count)]
        before = inputs()
        out = combine(before,settings)
        self.assertFalse(before)
        self.assertEqual(settings.budget.row_interpolation['accepted'],1)
        self.assertEqual(settings.budget.bytes,out.bytes)
        self.assertLess(np.linalg.norm(out.full()-a)/np.linalg.norm(a),4.5e-6)
        settings.budget.add(-out.bytes)
        del out
        before = inputs()
        with patch('fullwave.interpolation.interpolate',return_value=None):
            out = combine(before,settings)
        self.assertEqual(settings.budget.row_interpolation['attempts'],2)
        self.assertEqual(settings.budget.row_interpolation['accepted'],1)
        self.assertLess(np.linalg.norm(out.full()-a)/np.linalg.norm(a),4.5e-6)
        self.assertEqual(settings.budget.bytes,out.bytes)

    def test_budget(self):
        for h in (256,2048,4096):
            w = h*8
            width,k = dimensions(h,w,h)
            self.assertLessEqual(k,.75*width)
            for dtype in (np.complex64,np.complex128):
                self.assertGreater(workspace(h,w,dtype,h),(h*w+(h+w)*k)*np.dtype(dtype).itemsize)


if __name__=='__main__':
    unittest.main()
