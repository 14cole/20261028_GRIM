import cmath
import math
import unittest
import numpy as np
from ghost_backend.twod.samples import FIELDS, SampleTable, append_bistatic_cut

class BistaticFieldsTest(unittest.TestCase):
    def test_order_precision_scalar_phase_and_capacity(self):
        amplitudes=np.array([complex(-2, -0.), complex(0, -1.), complex(0, -0.), complex(-1e-152, 5e-153), complex(1, 1)])
        obs=np.array([80.,-7.,0.,5.,2.5])
        width=np.arange(5, dtype=float)
        level=.5*width-9.
        ref=[]
        per_cut=SampleTable(None,0,capacity=10)
        rows=[]
        for inc in [-55.,17.]:
            for dst in [rows,per_cut]:
                append_bistatic_cut(dst,1.5,inc,obs,width,level,amplitudes,3e-9)
            ref.extend([1.5,inc,obs[i],width[i],level[i],z.real,z.imag,math.degrees(cmath.phase(z)),3.e-9] for i,z in enumerate(amplitudes))
        np.testing.assert_array_equal(per_cut.data.view(np.uint64),np.asarray(ref).view(np.uint64))
        np.testing.assert_array_equal(np.asarray([[v[k] for k in FIELDS] for v in rows]).view(np.uint64),np.asarray(ref).view(np.uint64))
        with self.assertRaises(ValueError):
            append_bistatic_cut(per_cut,1.5,8.,obs,width,level,amplitudes,3e-9)
        self.assertEqual(len(per_cut),10)
if __name__=='__main__':
    unittest.main()
