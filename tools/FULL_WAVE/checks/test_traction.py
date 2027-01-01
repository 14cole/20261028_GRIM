"""Cross-check integrated surface moments against Maxwell fields at Gauss points."""
from unittest import TestCase

import numpy as np
from scipy import sparse

from fullwave.assembly import quadrature
from fullwave.topology import normals,norm
from .traction import evaluate
from .translation_test import derivative


def direct(t,k,z,y,eps,mu):
    """Reference tensor contraction. All traces point into this medium."""
    n = normals(t)
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    out = np.zeros((3,z.shape[-2],2,2),complex)
    for p in quadrature('six'):
        x = p[:3]@t
        basis = (x[:,None]-t)/((2*area)[:,None,None])
        def trace(a,b,sign,m):
            u = np.einsum('tis,tira->tras',basis,a)
            v = np.cross(n[:,None,None,:],u)
            v *= sign
            div = b.sum(1)/area[:,None,None]
            w = (1j*div/(k*m[:,None,None]))[:,:,:,None]*n[:,None,None,:]
            return v+w
        def stress(f,m):
            normal = np.einsum('trai,ti->tra',f,n)
            first = np.einsum('tra,trbi->trabi',normal,f)
            dot = np.einsum('trai,trbi->trab',f,f)
            tr = first+first.swapaxes(2,3)-np.einsum('trab,ti->trabi',dot,n)
            return np.einsum('trabi,t->irab',tr,area*m)
        out += p[-1]*(stress(trace(y,z,1,eps),eps)-stress(trace(z,y,-1,mu),mu))
    return k*out/(8j*np.pi)


class Traction(TestCase):
    def test_stress(self):
        rng = np.random.default_rng(81323)
        n = 11
        t = rng.normal(size=(n,3,3))
        j,m = [sparse.csr_matrix(rng.normal(size=(3*n,21))) for _ in range(2)]
        x = rng.normal(size=(21,58))+1j*rng.normal(size=(21,58))
        k = 15.75
        eps = rng.uniform(1.,3.,n)-.1j
        mu = rng.uniform(1.,2.,n)-.01j
        inside = np.ones(n,bool),eps,mu
        g = evaluate(t,k,normals(t),j,m,x,inside)
        je,me = [(a@x).reshape(n,3,-1,2) for a in (j,m)]
        air = direct(t,k,je,me,np.ones(n),np.ones(n))
        inner = direct(t,k,je,me,eps,mu)
        np.testing.assert_allclose(g['air'],air,rtol=1.e-12,atol=5.e-10)
        np.testing.assert_allclose(g['jump'],air-inner,rtol=1.e-12,atol=5.e-10)
        np.testing.assert_allclose(g['normal'],derivative(t,k,j,x)-derivative(t,k,m,x),atol=1.e-10)
        a = evaluate(t,k,normals(t),j,None,x)
        for v in a.values():
            np.testing.assert_allclose(v,derivative(t,k,j,x),atol=1.e-10)

    def test_transparent(self):
        t = np.eye(3)[None,:,:]
        x = np.arange(6).reshape(3,2).astype(complex)
        a = sparse.eye(3,format='csr')
        g = evaluate(t,5.,normals(t),a,a,x,(np.ones(1,bool),np.ones(1),np.ones(1)))
        np.testing.assert_array_equal(g['jump'],0.)
        self.assertGreater(abs(g['air']).max(),0.)
