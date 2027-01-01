"""New compression candidates must check the complete physical rectangle."""
from unittest import TestCase
from unittest.mock import patch
import numpy as np

from .strip_basis import METHODS, method
from .condense import compare


def z(rng, m, n):
    return np.asarray(rng.normal(size=(m,n))+1j*rng.normal(size=(m,n)), np.complex64)


class StripBasis(TestCase):
    def test_decaying(self):
        rng = np.random.default_rng(613)
        n, m = 710, 147
        a = (z(rng,m,39)*np.geomspace(1.,1.e-6,39)@z(rng,39,n)).astype(np.complex64)
        saved = a.copy()
        for name in METHODS[1:]:
            with self.subTest(name=name):
                info = {}
                trial = method(name)(a, 2.e-5, 80, None, info)
                if trial is None:
                    self.assertIn(info['status'], ['residual','decline'])
                else:
                    u, v, bound = trial
                    self.assertLessEqual(bound, 2.e-5)
                    self.assertLessEqual(compare(a,u,v), 2.02e-5)
                    self.assertLessEqual(len(v), 80)
                np.testing.assert_array_equal(a, saved)
        self.assertIsNotNone(method('gram')(a,2.e-5,80,None,{}))

    def test_residual_and_extension(self):
        rng = np.random.default_rng(617)
        a = z(rng,136,15)@z(rng,15,433)
        a[:,215] += z(rng,len(a),1)[:,0]
        # Omit this isolated variation from the training sketch deliberately.
        def missed(data, width):
            return np.ascontiguousarray(data[:,:width].T)
        with patch('checks.strip_basis._sample', missed):
            info = {}
            self.assertIsNone(method('sample')(a,2.e-5,92,None,info))
            self.assertEqual(info['status'], 'residual')
            u, v, bound = method('finish')(a,2.e-5,92,None,info)
            self.assertEqual(info['status'], 'extended')
            self.assertLessEqual(bound, 2.e-5)
            self.assertLess(compare(a,u,v), 2.02e-5)

    def test_reject(self):
        a = z(np.random.default_rng(10),140,767)
        for name in METHODS[1:]:
            self.assertIsNone(method(name)(a,2.e-5,48,None,{}))
            with self.assertRaises(InterruptedError):
                method(name)(a,2.e-5,48,lambda: True,{})
