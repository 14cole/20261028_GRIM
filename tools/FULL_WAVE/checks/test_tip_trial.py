"""Tests for the fixed-point comparison independent of GHOST and GRIM."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fullwave.topology import index,orient
from fullwave.symmetry import sector,detect
from .tip_trial import tips,profile,bodies,Size,controls


class TipStudy(unittest.TestCase):
    def cone(self):
        t = bodies.turned(profile('cone'),32)[:,:,[0,2,1]]*[1.,-1.,1.]
        m = index(t)
        orient(m)
        return m

    def test_cut(self):
        m = self.cone()
        x = tips(m)
        np.testing.assert_allclose(x,[[0.,0.,.31]],atol=1.e-14)
        sym = detect(m)
        self.assertGreater(sym.order,1)
        self.assertEqual(len(tips(sector(m,sym))),0)
        small = Size(x,.01,(.15,.2),None)
        np.testing.assert_allclose(small.sizes_at(x),[.0015])
        both = Size(x,.01,(.1,.7),small)
        np.testing.assert_allclose(both.sizes_at(np.array([[0.,0.,.31],[.005,0.,.31]])),[.001,.0025])

    def test_positions(self):
        with TemporaryDirectory() as d:
            path = Path(d)/'points.npy'
            t = self.cone().triangles
            old,_ = controls(path,'plain',{})(t,.02,20,None)
            new,_ = controls(path,'long',{})(t,.015,20,None)
            np.testing.assert_array_equal(old,new)
            extra,_ = controls(path,'chief',{})(t,.02,40,None)
            np.testing.assert_array_equal(extra[-20:],old)
            with self.assertRaisesRegex(ValueError,'outside'):
                controls(path,'restore',{})(t+1.,.02,20,None)
