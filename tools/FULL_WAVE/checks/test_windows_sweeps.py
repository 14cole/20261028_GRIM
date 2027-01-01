"""The runner-only comparison must preserve headroom and all complex bits."""
from unittest import TestCase

import numpy as np

from .windows_sweeps import external_limit,encode,decode,sequence


class Runner(TestCase):
    def test_guards(self):
        unit = 2**30
        for total,avail in [(16,14),(16,15.75),(8,3),(32,31),(4,.5)]:
            cap = external_limit(total*unit,avail*unit)
            self.assertLessEqual(cap,max(0.,avail-1.))
            self.assertLessEqual(cap,total-2.5)
            self.assertGreaterEqual(cap,0.)
            cap = external_limit(total*unit,avail*unit,four=True)
            self.assertLessEqual(cap,max(0.,avail-.75))
            self.assertLessEqual(cap,total-2.5)
            self.assertGreaterEqual(cap,0.)
        self.assertEqual(sequence(four=True),[('sharp',4.),('lean',4.),('default',4.)])
        self.assertEqual(external_limit(16*unit,14*unit,four=True),13.25)
        self.assertEqual(external_limit(16*unit,14*unit),13.)
        self.assertAlmostEqual(external_limit(16*unit,14*unit,True),11.48)

    def test_grid(self):
        rng = np.random.default_rng(13)
        value = rng.normal(size=(360,4))+1j*rng.normal(size=(360,4))
        for count in (3,4):
            v = value[:, :count]
            np.testing.assert_array_equal(decode(encode(v)),v)
        with self.assertRaises(ValueError):
            decode(encode(value[:, :2]))
