"""Check exact inclusion, junction flux and Schur corrections on physical fields."""
from unittest import TestCase

import numpy as np

from fullwave.assembly import Operator,fluxes,waves
from fullwave.files import frame
from fullwave.topology import Mesh,norm,normals
from .enrichment import nested,trials,field


def specimen(name):
    points = np.array([[0.,0.,0.],[.08,.01,0.],[0.,.08,0.],[.01,0.,.06],[0.,-.03,-.05]])
    if name=='closed':
        faces = [[0,2,1],[1,2,3],[0,3,2],[0,1,3]]
    elif name=='open':
        faces = [[0,1,2],[1,0,3]]
    else:
        faces = [[0,1,2],[1,0,3],[0,1,4]]
    return Mesh(points,np.array(faces),np.arange(len(faces)))


class Enriched(TestCase):
    def test_basis(self):
        for name in ('closed','open','tee'):
            for style in ('star','red'):
                with self.subTest(style=style,shape=name):
                    m = specimen(name)
                    q = nested(m,style)
                    old = fluxes(m)[0].toarray()
                    fine = fluxes(q.mesh)[0].toarray()
                    a = q.mapping.toarray()
                    self.assertEqual(a.shape,fine.shape)
                    p = np.linalg.lstsq(fine,a,rcond=None)[0]
                    self.assertEqual(np.linalg.matrix_rank(p),len(p))
                    np.testing.assert_allclose(fine@p,a,atol=2.e-15)
                    np.testing.assert_allclose(normals(q.mesh.triangles),
                                               normals(m.triangles).repeat(q.children,axis=0),atol=2.e-15)
                    def values(t,u,x):
                        shape = (len(t),3,-1)
                        div = norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
                        return np.einsum('tqi,tqn->tin',x[:,None,:]-t,u.reshape(shape))/div[:,None,None]
                    t = q.mesh.triangles
                    point = np.array([.31,.47,.22])@t
                    lifted = old.reshape(len(m.faces),3,-1).repeat(q.children,axis=0)
                    np.testing.assert_allclose(values(m.triangles.repeat(q.children,axis=0),lifted,point),
                                               values(t,a[:,:q.old],point),atol=5.e-14)
                    # Every original triangle has balanced net interior flux.
                    charge = a.reshape(len(m.faces),q.children*3,-1).sum(axis=1)
                    np.testing.assert_allclose(charge[:,:q.old],old.reshape(len(m.faces),3,-1).sum(axis=1))
                    np.testing.assert_allclose(charge[:,q.old:],0.,atol=3.e-16)

    def test_fully_coupled(self):
        r,pol = frame([0.,28.,120.],[11.,3.,46.])
        for name,s in [('closed',.03),('tee',0.)]:
            for style in ('star','red'):
                with self.subTest(style=style,shape=name):
                    h = nested(specimen(name),style)
                    independent = fluxes(h.mesh)[0]
                    def dense(mapping):
                        op = Operator(h.mesh,mapping,18.,share=s,high=True)
                        z = op.submatrix(np.arange(op.size))
                        b,w = waves(h.mesh,mapping,18.,r,pol,share=s,threads=1)
                        return z,b,w
                    z,b,w = dense(h.mapping)
                    got,info = trials(z,b,w,h.old,h.bubbles,18.)
                    other,rhs,v = dense(independent)
                    expected = field(v,np.linalg.solve(other,rhs),18.)
                    np.testing.assert_allclose(got['full'],expected,rtol=5.e-12,atol=1.e-14)
                    self.assertLess(info['reaction'],1.e-12)
                    self.assertLess(info['residual'],1.e-12)
