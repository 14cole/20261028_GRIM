"""Challenge the experiment-only routing without importing a solver."""
import unittest
from types import SimpleNamespace as Bag
import numpy as np
import selective as s

def target(eps=8.,mu=1.,pol='TE',incident=False):
    props=[dict(has_incident=True,eps=1.,mu=1.),dict(has_incident=False,eps=1.,mu=1.),
           dict(has_incident=incident,eps=eps,mu=mu)]
    layout=dict(ifaces=[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2)],
                region_props=props,dof_map={(1,'minus'):(1,2),(1,'plus'):(5,2)})
    return Bag(n=8,oracle=Bag(pol=pol,layout=layout),tree=Bag(weighted=True),
               order=np.array([1,7,0,3,6,5,2,4]))

class TestSelector(unittest.TestCase):
    def setUp(self):s.mode='interface'
    def tearDown(self):s.mode='base'
    def test_internal(self):
        self.assertEqual(list(s.identify(target())),[1,0,0,0,1,1,1,0])
        self.assertIsNone(s.identify(target(incident=True)))
        body=target()
        body.oracle.layout['ifaces'][0]['r_m']=-1
        self.assertIsNone(s.identify(body))
    def test_contrast(self):
        for t in [target(7.99999),target(0.),target(10.,1.,'TM'),target(1.,10.,'TE')]:
            self.assertIsNone(s.identify(t))
        for t in [target(8.),target(.125),target(6.-6j),target(1.,9.,'TM')]:
            self.assertEqual(s.identify(t).sum(),4)
    def test_rows_not_columns(self):
        m=s.identify(target())
        self.assertEqual(s.scale(m,1,4,[0,4]),(1.,1.))
        self.assertEqual(s.scale(m,0,2,[1,2]),(.5,1.))
        self.assertEqual(s.scale(None,0,2,[1,2]),(1.,1.))
    def test_other_formulations(self):
        t=target()
        t.tree.weighted=False
        self.assertIsNone(s.identify(t))
        t.tree.weighted=True
        t.oracle.layout=None
        self.assertIsNone(s.identify(t))
    def test_base_and_half(self):
        for choice,x in [('base',1.),('half',.5)]:
            s.mode=choice
            for mask in (None,s.identify(target())):
                self.assertEqual(s.scale(mask,0,2,[4]),(x,x))
if __name__=='__main__':unittest.main()
