"""Uniform coatings with physically truncated dihedral edges."""
from dataclasses import replace
import unittest

import numpy as np
from scipy.spatial import ConvexHull

from fullwave import solve,Options
from fullwave.bevel import bevel,compare
from fullwave.regions import coat
from fullwave.topology import contacts,index,norm,orient,prepare_pec,signed_volume


def prism(split=False):
    # Same finite wedge on z = 0, .05. Optionally give each end a
    # radial edge on the bisector instead of one straddling triangle.
    x = np.array([[0.,0.,0.],[.1,-.01,0.],[.1,.01,0.],[.1,0.,0.]])
    if split:
        t = [[0,3,1],[0,2,3],[4,5,7],[4,7,6],[0,1,5],[0,5,4],
             [1,3,7],[1,7,5],[3,2,6],[3,6,7],[2,0,4],[2,4,6]]
    else:
        x = x[:3]
        t = [[0,2,1],[3,4,5],[0,1,4],[0,4,3],[1,2,5],[1,5,4],[2,0,3],[2,3,5]]
    return np.vstack([x,x+[0.,0.,.05]])[t]


def outer(d):
    x = np.array([-d,.1+d])
    width = x*.1+d*np.hypot(1.,.1)
    c = np.c_[x,width,[-d,-d]]
    c = np.r_[c,c*[1.,-1.,1.]]
    return np.r_[c,c+[0.,0.,.05+2.*d]]


def model():
    s = dict(minus='pec',plus='air',
             layers=[dict(material='a',thickness_m=.0006),dict(material='b',thickness_m=.0004)])
    return s,{'a':dict(eps=[2.3,-.11]),'b':dict(eps=[2.3,-.11])}


class BevelTest(unittest.TestCase):
    def test_planar_offsets(self):
        spec,media = model()
        for split in (False,True):
            t = prism(split)
            for rotation,shift in [(np.eye(3),np.zeros(3)),
                                   (np.array([[0.,1.,0.],[1.,0.,0.],[0.,0.,1.]]),[12.,.2,-2.])]:
                x = np.roll(t[::-1],1,axis=1)@rotation+shift
                y,b,p = coat(x,np.zeros(len(x),int),[spec],media,bevel_ratio=3.)
                self.assertEqual(len(p),3)
                self.assertEqual(len(contacts(index(y))),0)
                for j,d in enumerate([0.,.0006,.001]):
                    block = y[b==j]
                    skin = index(block)
                    stored = skin.faces
                    orient(skin)
                    np.testing.assert_array_equal(stored,skin.faces)
                    hull = ConvexHull(outer(d)@rotation+shift)
                    self.assertAlmostEqual(signed_volume(block)/hull.volume,1.,places=10)
                    g = skin.points@hull.equations[:,:3].T+hull.equations[:,3]
                    np.testing.assert_allclose(g.max(1),0.,atol=2.e-12)

    def test_resample(self):
        spec,media = model()
        args = dict(mesh=prism(),frequencies=[.65],azimuths=[0.,28.],progress=None,
                    blocks={'*':spec},materials=media)
        opts = dict(minimum=100,threads=1,bevel_ratio=3.)
        two = solve(**args,options=opts)
        spec['layers'] = [dict(material='a',thickness_m=.001)]
        one = solve(**args,options=opts)
        np.testing.assert_allclose(two.field,one.field,atol=2.e-12)
        self.assertLess(two.diagnostics[0]['reciprocity_relative_peak'],.002)
        for key in ('alerts','notes'):
            self.assertTrue(any('Beveled' in x for x in one.diagnostics[0][key]))

    def test_ambiguous(self):
        spec,media = model()
        x = prism()
        with self.assertRaisesRegex(ValueError,'fold or tip'):
            coat(x,np.zeros(len(x),int),[spec],media)
        with self.assertRaisesRegex(ValueError,'uniform'):
            coat(x,np.arange(len(x))%2,[spec,dict(minus='pec',plus='air')],media,bevel_ratio=3.)
        with self.assertRaisesRegex(ValueError,'threshold'):
            coat(x,np.zeros(len(x),int),[spec],media,bevel_ratio=np.sqrt(101.))
        with self.assertRaisesRegex(ValueError,'No sharp'):
            coat(x,np.zeros(len(x),int),[spec],media,bevel_ratio=12.)
        with self.assertRaisesRegex(ValueError,'requires layers'):
            solve(x,[1.],[0.],options={'bevel_ratio':3.},plan=True,progress=None)
        for ratio in (1.5,True,'3',np.inf):
            with self.assertRaises(ValueError):
                Options(bevel_ratio=ratio).settings()
        m = prepare_pec(x)
        with self.assertRaises(InterruptedError):
            bevel(m,np.array([0.,.001]),3.,5.,lambda: True)
        d = bevel(m,np.array([0.,.001]),3.,5.)
        for other in [replace(d,ridges=d.ridges+.001),replace(d,endpoints=d.endpoints[1:])]:
            with self.assertRaisesRegex(ValueError,'original ridge'):
                compare(d,other,.02,.001,None)
        self.assertLess(norm(d.motion).max(),2.)
        m.faces = m.faces[:,::-1]
        with self.assertRaisesRegex(ValueError,'reentrant'):
            bevel(m,np.array([0.,.001]),3.,5.)


if __name__=='__main__':
    unittest.main()
