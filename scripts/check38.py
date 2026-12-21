"""Small checks of fixture generation, geometry handling and fit selection."""
import unittest
from types import SimpleNamespace as Obj
import numpy as np
from geo38 import xy,coordinates,text
from pair38 import focus

class Cases(unittest.TestCase):
    def test_circle_shift(self):
        for n in (64,328):
            scale=1+(1-np.cos(2*np.pi/n))/6
            for x,y in zip(xy('ring',n),coordinates('ring',n,'mean')):
                np.testing.assert_allclose(y,x*scale,rtol=1e-14,atol=2e-16)
    def test_polygon(self):
        for family in ('ring','skew','lobes'):
            for x,y in zip(xy(family,328),coordinates(family,656,'fixed')):
                np.testing.assert_array_equal(x,y[::2])
                np.testing.assert_array_equal(y[1::2],(x+np.roll(x,-1,0))/2)
    def test_one_boundary(self):
        x=xy('skew',656)
        p=coordinates('skew',656,'fixed')
        for i,v in enumerate(('inner','outer')):
            trial=coordinates('skew',656,v)
            np.testing.assert_array_equal(trial[i],p[i])
            np.testing.assert_array_equal(trial[1-i],x[1-i])
    def test_no_tangent(self):
        for family in ('ring','skew','lobes'):
            for x,y in zip(xy(family,328),coordinates(family,328,'mean')):
                t=np.roll(x,-1,0)-np.roll(x,1,0)
                self.assertLess(abs(((x-y)*t).sum(1)).max(),1.e-16)
    def test_materials(self):
        for family in ('skew','ring','lobes'):
            def data(v):return text(family,328,v,400,0).split("Dielectrics:")[-1]
            self.assertEqual(data('sample'),data('mean'))
    def test_high_contrast(self):
        m=Obj(_fit_scales=lambda t:(np.ones(t.n),np.ones(t.n)))
        focus(m)
        props=[dict(eps=c,mu=1,has_incident=(i==0)) for i,c in enumerate([1,10,400])]
        layout=dict(region_props=props,ifaces=[dict(r_m=0,r_p=1),dict(r_m=2,r_p=1)],dof_map={(1,'minus'):(2,1)})
        t=Obj(oracle=Obj(layout=layout,pol='TE'),n=4,order=np.array([3,0,2,1]))
        np.testing.assert_array_equal(m._fit_scales(t)[1],[1,1,4,1])
        t.oracle.pol='TM'
        np.testing.assert_array_equal(m._fit_scales(t)[1],np.ones(4))
    def test_equal_area_order(self):
        def area(z):
            return abs(z[:,0]@np.roll(z[:,1],1)-z[:,1]@np.roll(z[:,0],1))/2
        ref=np.pi*.1**2
        for v,c in [('sample',4),('mean',16)]:
            a,b=[abs(area(coordinates('ring',n,v)[0])-ref) for n in (64,128)]
            self.assertAlmostEqual(a/b,c,delta=.05)
if __name__=='__main__':unittest.main()
