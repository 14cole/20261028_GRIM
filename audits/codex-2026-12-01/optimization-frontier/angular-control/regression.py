"""Incident loads keep empty, masked, and batch-cache behavior across the phase change."""
import json
import sys
import unittest
from pathlib import Path
import numpy as np

root=Path(sys.argv.pop(1))
sys.path.insert(0,str(root/"tools/GHOST"))
from ghost_backend.twod.assembly import kernels
from ghost_backend.twod.assembly.session import AssemblySession, _SESSION
from ghost_backend.twod.geometry import LinearElement, LinearMesh, LinearNode


def mesh_of_order(degree):
    a=np.array([15.2,-18.1]); b=a+np.array([.061,-.081]); edge=b-a
    length=np.linalg.norm(edge); tangent=edge/length
    coords=[a,b]+[a+edge*j/degree for j in range(1,degree)]
    return LinearMesh([LinearNode(x,(i,0)) for i,x in enumerate(coords)],[
        LinearElement("test",2,0,0,0,tuple(range(degree+1)),a,b,(a+b)/2,
                      tangent,np.array([-tangent[1],tangent[0]]),length,0)])


class IncidentLoads(unittest.TestCase):
    angles=np.array([-71.1,23.7,91.5])
    k=18.9

    def test_empty_object(self):
        mesh=LinearMesh([],[])
        for mask in (None,[]):
            for u in kernels.incident_loads(mesh,self.k,self.angles,element_mask=mask):
                self.assertEqual(u.shape,(0,3))

    def test_mask_and_buffer_validation(self):
        mesh=mesh_of_order(1)
        a,b=kernels.incident_loads(mesh,self.k,self.angles,element_mask=[False])
        np.testing.assert_array_equal(a,np.zeros((2,3)))
        np.testing.assert_array_equal(b,a)
        a[:]=2+3j;b[:]=-1+2j
        u,d=kernels.incident_loads(mesh,self.k,self.angles,bu=a,bdn=b,element_mask=[False])
        self.assertIs(u,a);self.assertIs(d,b)
        np.testing.assert_array_equal(u,np.full((2,3),2+3j))
        np.testing.assert_array_equal(d,np.full((2,3),-1+2j))
        with self.assertRaisesRegex(ValueError,"mask size"):
            kernels.incident_loads(mesh,self.k,self.angles,element_mask=[])
        with self.assertRaisesRegex(ValueError,"Observation coefficients"):
            kernels.incident_loads(mesh,self.k,self.angles,element_mask=[False],observation_coefficients=[])

    def test_projection_cache_on_empty_and_mask(self):
        mesh=mesh_of_order(1); empty=LinearMesh([],[])
        session=AssemblySession();session.plane_wave_loads["monostatic"]=True
        dirs=kernels.directions(self.angles)
        def cached(obj,mask):
            return kernels._cached_loads(obj,self.k,dirs,mask)
        with _SESSION.override(session):
            before=kernels.incident_loads(mesh,self.k,self.angles)
            np.testing.assert_array_equal(cached(mesh,None)["u"],before[0])
            kernels.incident_loads(mesh,self.k,self.angles,element_mask=[False])
            self.assertIsNone(cached(mesh,None))
            np.testing.assert_array_equal(cached(mesh,[False])["u"],np.zeros((2,3)))
            kernels.incident_loads(empty,self.k,self.angles)
            self.assertIsNone(cached(mesh,[False]))
            self.assertEqual(cached(empty,None)["dn"].shape,(0,3))
            after=kernels.incident_loads(mesh,self.k,self.angles)
            for a,b in zip(before,after): np.testing.assert_array_equal(a,b)
            kernels.incident_loads(empty,self.k,self.angles,retain_projection=False)
            self.assertIsNone(cached(mesh,None))

    def test_element_vs_batched_nonempty(self):
        for degree in (1,2,3):
            with self.subTest(degree=degree):
                mesh=mesh_of_order(degree);elem=mesh.elements[0]
                u,d=kernels.incident_loads(mesh,self.k,self.angles)
                expected=kernels.incident(elem,self.k,self.angles)
                dn=kernels.incident_dn(elem,self.k,self.angles)
                np.testing.assert_allclose(u,expected,rtol=2e-13,atol=1e-15)
                np.testing.assert_allclose(d,dn,rtol=2e-13,atol=2e-14)
if __name__=="__main__":
    unittest.main(verbosity=2)
