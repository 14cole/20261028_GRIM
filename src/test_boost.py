import unittest
import numpy as np
from types import SimpleNamespace
from contrast import boosts
class TestGroups(unittest.TestCase):
    def setUp(self):
        self.t=SimpleNamespace(oracle=SimpleNamespace(),n=12,order=np.array([6,8,2,11,3,1,7,10,0,4,5,9]))
        self.data=dict(ifaces=[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2),dict(r_m=1,r_p=3)],
              region_props=[dict(eps=e,mu=m,has_incident=i==0) for i,(e,m) in enumerate([(1,1),(4,1),(64,1),(5,1)])],
              dof_map={(i,side):(4*i+2*j,2) for i in range(3) for j,side in enumerate(('minus','plus'))})
        self.t.oracle.layout=self.data
    def get(self):
        a=boosts(self.t,'I')
        return a if a is None else a[np.argsort(self.t.order)]
    def test_materials(self):
        np.testing.assert_array_equal(self.get(),[1]*4+[2]*4+[1]*4)
        self.data['region_props'][3]['mu']=1.e6j
        np.testing.assert_array_equal(self.get(),[1]*4+[2]*4+[6]*4)
        self.data['region_props'][2]['eps']=0
        self.assertIsNone(self.get())
    def test_eligibility(self):
        self.data['ifaces'][1].update(r_m=0)
        self.assertIsNone(self.get())
        self.data['ifaces'][1].update(r_m=1)
        self.data['ifaces'][2].update(r_p=-1)
        self.assertIsNone(self.get())
        self.t.oracle.layout=None
        self.assertIsNone(self.get())
    def test_channel(self):
        self.t.oracle.pol='TE'
        self.assertTrue(np.array_equal(boosts(self.t,'P'),self.get()[self.t.order]))
        self.t.oracle.pol='TM'
        self.assertIsNone(boosts(self.t,'Q'))
        self.data['region_props'][2]['mu']=16
        self.assertTrue(np.array_equal(boosts(self.t,'P'),self.get()[self.t.order]))
    def test_boundary(self):
        self.data['region_props'][2]['eps']=31.999
        self.assertIsNone(self.get())
        self.data['region_props'][2]['eps']=32.
        self.assertAlmostEqual(self.get()[6],8.**.25)
if __name__=='__main__':unittest.main()
