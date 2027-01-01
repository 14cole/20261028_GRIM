"""Independent checks for the exploratory three-dimensional FEM-BI comparison."""
import unittest
import numpy as np

from . import edge_fem as fem
from .fem_cases import sphere
from .tensor_reference import R,CENTER,PROFILES,material,C0,fields


def trial(dom,profile='constant',kind='none',az=(17.,-106.),el=(30.,-46.),tx=None):
    p = PROFILES[profile]
    eps,mu = material(p.eps,kind),material(p.mu,kind)
    return fem.run(dom,1.32/R,eps,mu,az,el,tx)


class EdgeCases(unittest.TestCase):
    def test_shape_integrals_and_volume(self):
        for level in [0,1,2]:
            mesh = sphere(level,True)
            self.assertAlmostEqual(mesh.volume,4*np.pi/3*R**3,places=14)
            self.assertEqual(len(mesh.cells),20*8**level)
            self.assertEqual(mesh.m,30*4**level)
            t = mesh.boundary.points[mesh.cells]
            line = t[:,fem.EDGES[:,1]]-t[:,fem.EDGES[:,0]]
            h = 1./np.sqrt(5.)
            samples = []
            for i,(_,_,w,curl) in enumerate(fem.shapes(mesh)):
                # Recover nodal values from the invertible quadrature rule.
                # An edge shape has no tangential component on other edges.
                samples.append(w)
                if i==0:
                    first = curl
                np.testing.assert_allclose(curl,first)
            nodal = (np.array(samples)-(1.-h)*np.mean(samples,axis=0))/h
            means = nodal[fem.EDGES].mean(1)
            values = np.einsum('etfi,tei->tef',means,line)
            np.testing.assert_allclose(values,np.broadcast_to(np.eye(6),values.shape),atol=2.e-13)

    def test_opposite_jump(self):
        mesh = sphere(0,False)
        c = fem.rotation(mesh)
        self.assertGreater(np.linalg.norm(c),1.)
        np.testing.assert_allclose(c+c.T,0.,atol=1.e-15)
        # Projection of the incoming plane wave alone is not transparent.
        # The scattered-field source and both volume reactions vanish.
        data,info = trial(mesh,'air')
        self.assertLess(info['residual'],1.e-11)
        self.assertLess(info['asymmetry'],1.e-12)
        self.assertGreater(abs(data['trace']).max(),1.e-6)
        for key in ['volume','scattered','polarization']:
            np.testing.assert_array_equal(data[key],0.)

    def test_numbering_and_reciprocity(self):
        x,c = fem.ball(0,R,CENTER)
        a = fem.domain(x,c)
        b = fem.domain(x,c[::-1, [2,0,1,3]])
        v,_ = trial(a,'contrast','smooth')
        w,_ = trial(b,'contrast','smooth')
        for key,z in v.items():
            np.testing.assert_allclose(w[key],z,atol=1.e-13)
        for key in ['trace','polarization']:
            np.testing.assert_allclose(v[key][:,2],v[key][:,3],atol=1.e-13)
        # Reciprocity also interchanges the total/volume and scattered/trace tests.
        np.testing.assert_allclose(v['volume'],v['scattered'][:,[0,1,3,2]],atol=1.e-13)

    def test_against_bessel(self):
        az,el,tx = [17.,-106.],[30.,-46.],(23.,17.)
        truth = fields('constant',1.32/R*C0/(2.e9*np.pi),az,el,tx,analytic=True)
        errors = []
        for level in (0,1):
            data,info = trial(sphere(level,False),az=az,el=el,tx=tx)
            errors.append([np.linalg.norm(x-truth)/np.linalg.norm(truth) for x in data.values()])
            self.assertLess(info['residual'],2.e-12)
        self.assertTrue(np.all(np.array(errors[1])<np.array(errors[0])*.6))
        self.assertLess(max(errors[1]),.32)


if __name__=='__main__':
    unittest.main()
