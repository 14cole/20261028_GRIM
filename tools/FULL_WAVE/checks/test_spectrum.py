"""Production Cartesian products against the unpruned double-precision convolution."""
import unittest

import numpy as np

from fullwave.volume import Convolution
from fullwave.native import multiply_spectrum
from .fft_control import Convolution as Control
from .fft_ops import mixed


class Products(unittest.TestCase):
    def test_cross_product(self):
        rng = np.random.default_rng(29)
        for size in (1,3,8,31,128,129):
            for c in (3,6):
                shape = (size,2,3)
                def make(n):
                    return rng.normal(size=(n,*shape))+1j*rng.normal(size=(n,*shape))
                s,v = make(c+3),make(c)
                y = mixed(s,v)
                original = s.copy()
                multiply_spectrum(s,v)
                np.testing.assert_allclose(v,y,rtol=2.e-15,atol=2.e-14)
                np.testing.assert_array_equal(s,original)

    def test_refuse(self):
        v = np.ones((3,4,7,6),complex)
        s = np.ones((6,4,7,6),complex)
        for bad,other in [(v,v),(s[:,:,:-1],v),(s,s[:3]),(s,v[...,::-1]),
                          (s,v.astype('F')),(s[:0],v),(s.ravel(),v.ravel())]:
            with self.assertRaises(ValueError):
                multiply_spectrum(bad,other)
        v.flags.writeable = False
        with self.assertRaises(ValueError):
            multiply_spectrum(s,v)

    def test_sparse(self):
        rng = np.random.default_rng(25)
        for shape in [(1,2,3),(5,6,7),(8,14,4),(11,15,12)]:
            active = np.argwhere(rng.uniform(size=shape)>.55)
            active = active[rng.permutation(len(active))]
            for mag in (False,True):
                with self.subTest(shape=shape,magnetic=mag):
                    old = Control(shape,.38,active,mag)
                    new = Convolution(shape,.38,active,mag)
                    original = new.spectrum.copy()
                    v = (rng.normal(size=(len(active),old.components))+
                         1j*rng.uniform(size=(len(active),old.components)))
                    for a in [v,v[::-1],np.asfortranarray(v),v.astype('F')]:
                        before = a.copy()
                        np.testing.assert_allclose(new.apply(a),old.apply(a),rtol=2.e-13,atol=5.e-14)
                        np.testing.assert_array_equal(a,before)
                    np.testing.assert_array_equal(new.spectrum,original)

    def test_interrupt(self):
        active = np.array([[0,2,4]])
        stop = False
        op = Convolution((3,4,7),.2,active,False,lambda:stop)
        stop = True
        with self.assertRaises(InterruptedError):
            op.apply(np.ones((1,3)))
