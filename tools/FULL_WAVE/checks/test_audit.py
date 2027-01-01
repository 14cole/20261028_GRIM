"""Keep the independent coverage classification consistent with the runtime."""
import unittest

import numpy as np

from fullwave.refinement import compare
from .prime_audit import flags,audit


class Coverage(unittest.TestCase):
    def test_local(self):
        # The last row is too weak to cause a run alert. It is still scored.
        fine = np.array([[1,1],[1.e-2,.015],[.003,.004],[1.e-6,5.e-8]],complex)
        coarse = fine*np.array([[1j,1],[.8,1.01],[1.1,1j],[.1,1j]])
        mag,alert,_ = flags(fine,coarse)
        np.testing.assert_array_equal(mag,[[0,0],[1,0],[0,0],[0,0]])
        np.testing.assert_array_equal(alert,[[1,0],[1,0],[0,1],[0,0]])
        data = {'alerts':[]}
        compare(fine,coarse,data)
        self.assertEqual(data['check_over_1db_count'],int(mag.sum()))
        self.assertEqual(data['check_phase_extra_count'],int((alert&~mag).sum()))
        self.assertGreater(data['check_weak_over_3db_count'],0)

    def test_false_negative(self):
        both = np.array([[1.,.5],[1.e-3,.25]])
        control = 20.*np.log10(both*np.sqrt(4.*np.pi))
        control[0,0] -= 6.
        control[1,0] += 10.
        score = audit(both,both,control)
        self.assertEqual(score['fine']['off'],1)
        self.assertEqual(score['weak_fine']['off'],1)
        self.assertEqual(score['fine']['detected'],0)
        self.assertAlmostEqual(score['fine']['worst_quiet'],6.)
        self.assertAlmostEqual(score['weak_coarse']['worst_quiet'],10.)
