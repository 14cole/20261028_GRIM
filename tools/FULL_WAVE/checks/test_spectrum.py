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

    def test_reflection(self):
        rng = np.random.default_rng(11)
        for shape in [(1,1,1),(1,3,8),(11,4,5),(4,6,10),(11,22,27)]:
            h = tuple(n//2+1 for n in shape)
            coords = np.indices(shape).reshape(3,-1)
            side = np.array(shape)[:,None]
            src = tuple(np.minimum(coords,side-coords))
            x,y,z = np.where(coords<=side//2,1.,-1.)
            parity = np.array([x*x,y*y,z*z,x*y,y*z,z*x,x,y,z])
            for c in (3,6):
                def values(size):
                    return rng.normal(size=size)+1j*rng.normal(size=size)
                a = values((c+3,*h))
                v = values((c,*shape))
                full = (a[(slice(None),*src)]*parity[:c+3]).reshape(c+3,*shape)
                expected = mixed(full,v)
                multiply_spectrum(a,v,octant=True)
                np.testing.assert_allclose(v,expected,rtol=2.e-15,atol=3.e-14)
                if shape!=(1,1,1):
                    with self.assertRaises(ValueError):
                        multiply_spectrum(a,v)
                    with self.assertRaises(ValueError):
                        multiply_spectrum(np.ascontiguousarray(full),v,octant=True)

    def test_sparse(self):
        rng = np.random.default_rng(25)
        for shape in [(1,1,1),(1,2,3),(5,6,7),(8,14,4),(11,15,12),(12,17,23)]:
            active = np.argwhere(rng.uniform(size=shape)>.55)
            if not len(active):
                active = np.zeros((1,3),int)
            active = active[rng.permutation(len(active))]
            for mag in (False,True):
                with self.subTest(shape=shape,magnetic=mag):
                    old = Control(shape,.38,active,mag)
                    new = Convolution(shape,.38,active,mag)
                    self.assertEqual(new.spectrum.shape,(new.components+3,*(n//2+1 for n in new.shape)))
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

    def test_spectrum_budget(self):
        from fullwave import solve
        from .volume_orbits import job
        for name in ('cube','sphere'):
            args = job(name,2,6,.7)
            plan = solve(**args,plan=True)[0]
            row = solve(**args).diagnostics[0]
            self.assertEqual(row['spectrum_bytes'],plan['estimated_spectrum_bytes'])
            self.assertEqual(row['fft_shape'],plan['fft_shape'])
            self.assertLess(row['spectrum_bytes'],16*2*np.prod(row['fft_shape']))
