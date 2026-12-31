"""Independent field integrals, checked physical continuation and no feedback."""
import unittest
import numpy as np

from fullwave import solve
from fullwave.assembly import quadrature,fluxes
from fullwave.boundary import opaque_maps
from fullwave.interior import locations,field_matrix
from fullwave.topology import prepare_pec,winding
from orchestration.checks.full_wave import bodies


class InteriorTest(unittest.TestCase):
    def test_off_surface_direct_integral(self):
        m = prepare_pec(bodies.box([0.,0.,0.],[.12,.1,.15]))
        t = m.triangles
        j,mm,_ = opaque_maps(fluxes(m)[0],np.ones(len(t)))
        k = 8.1
        # Away from the surface an ordinary high-order quadrature of
        # grad(G) is independent of the native edge moment recurrence.
        data = quadrature(34)
        y = data[:,:3]@t
        for x,tol in [(np.array([.06,.05,.075]),1.e-9),(np.array([-.9,.8,-1.]),2.e-5)]:
            d = x-y
            r = np.linalg.norm(d,axis=-1)
            g = data[:,3]*np.exp(-1j*k*r)/(4*np.pi*r)
            grad = d*((-1.-1j*k*r)*g/r**2)[:,:,None]
            ef = []
            mf = []
            for i in range(3):
                f = .5*(y-t[:,i,None])
                ef.append(-1j*(k*f*g[:,:,None]+grad/k).sum(1))
                mf.append(np.cross(f,grad).sum(1))
            expected = (j.T@np.stack(ef,1).reshape(-1,3)+mm.T@np.stack(mf,1).reshape(-1,3)).T
            got = field_matrix(m,j,mm,k,[x])
            self.assertLess(np.linalg.norm(got-expected)/np.linalg.norm(expected),tol)

    def test_interior(self):
        t = bodies.ball_mesh(.1,2)
        x,clearance = locations(t,.033,17,None)
        self.assertEqual(len(x),17)
        np.testing.assert_allclose(winding(t,x),1.)
        self.assertGreater(clearance.min(),.01)
        for tx in [None,(14.,33.)]:
            args = dict(mesh=t,frequencies=[.6],azimuths=[-35.,17.],transmitter=tx,progress=None)
            a = solve(**args,options=dict(minimum=530))
            b = solve(**args,options=dict(minimum=530,interior_points=0))
            np.testing.assert_allclose(a.field,b.field,atol=1.e-13)
            check = a.diagnostics[0]['interior']
            self.assertEqual(check['samples'],40 if tx else 80)
            self.assertLess(check['max_field'],.13)
            self.assertNotIn('interior',b.diagnostics[0])
