"""Maxwell controls on smooth, non-axisymmetric, star-shaped boundaries.

Separate exterior and interior expansions fitted directly on the analytic
interface. No triangular surface, equivalent currents, quadrature or far
field routine from the public solver. See star_report for convergence.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.linalg import lstsq
from scipy.spatial.transform import Rotation

from .multipoles import C0,ETA,orders,quadrature,radial,vectors,looks_of


@dataclass(frozen=True)
class Surface:
    """An ellipsoidal radius plus a homogeneous polynomial in unit coordinates."""
    scale: float = .052
    axes: tuple = (1.,1.,1.)
    rotation: tuple = (.39,-.65,.83)
    center: tuple = (.063,-.041,.013)
    terms: tuple = ()

    def boundary(self,v):
        """Return radius, outward normal and dS/dΩ. Rows of v are unit vectors."""
        rot = Rotation.from_rotvec(self.rotation).as_matrix()
        u = v@rot
        b = u/np.square(self.axes)
        r = np.einsum('ij,ij->i',u,b)**(-.5)
        g = -r[:,None]**3*b
        for gain,powers in self.terms:
            r += gain*(u**powers).prod(1)
            for j,m in enumerate(powers):
                if m:
                    exponents = list(powers)
                    exponents[j] -= 1
                    g[:,j] += m*gain*(u**exponents).prod(1)
        if r.min()<=0.:
            raise ValueError('Use a strictly positive radius')
        g = g@rot.T
        normal = v-(g-v*np.einsum('ij,ij->i',g,v)[:,None])/r[:,None]
        size = np.linalg.norm(normal,axis=1)
        r *= self.scale
        return r,normal/size[:,None],size*r**2

    def point(self,d):
        return np.asarray(self.center)+d*self.boundary(d)[0][:,None]


def em(vector,v,rho,degree,n,mu,outgoing):
    """Two blocks of electric waves and the two paired normalized magnetic waves."""
    ell,_ = orders(degree)
    y,t,b = vector
    p,q = radial(degree,rho,outgoing)
    a = p[:,ell-1]
    m = t*a[:,None,:]
    d = b*q[:,None,ell-1]
    d += (y*a*np.sqrt(ell*(ell+1))/rho[:,None])[:,None,:]*v[:,:,None]
    return np.concatenate([m,d],2),(-1j*n/mu)*np.concatenate([d,m],2)


def system(shape,k,load,degree,grid,r,pol,check=False):
    """Enforce tangential data. A second independently rotated grid checks the result."""
    v,w = quadrature(grid)
    if check:
        v = v@Rotation.from_rotvec([-.236,.113,.71]).as_matrix()
    radius,normal,s = shape.boundary(v)
    axis = np.eye(3)[abs(normal).argmin(axis=1)]
    t = np.cross(normal,axis)
    t /= np.linalg.norm(t,axis=1)[:,None]
    frame = np.stack([t,np.cross(normal,t)],axis=1)
    vector = vectors(v,degree)
    eps,mu = load if isinstance(load,tuple) else (1.,1.)
    def traces(e,h):
        et,ht = frame@e,frame@h
        if isinstance(load,tuple):
            return np.concatenate((et,ht),1)
        return et+(load/ETA)*ht[:,::-1]*np.array([1.,-1.])[None,:,None]
    p = radius[:,None]*v
    shift = np.exp(1j*k*((p+shape.center)@r.T))
    def incident(x):
        return (shift[:,None,:,None]*x.transpose(2,0,1)[None]).reshape(len(v),3,-1)
    b = -traces(incident(pol),incident(np.cross(pol,r[:,None,:])))
    a = traces(*em(vector,v,k*radius,degree,1.,1.,True))
    if isinstance(load,tuple):
        n = np.sqrt(complex(eps*mu))
        interior = traces(*em(vector,v,k*radius*n,degree,n,mu,False))
        a = np.concatenate([a,-interior],axis=2)
    scale = np.sqrt(w*s/(4.*np.pi*shape.scale**2))
    def rows(x):
        if not check:
            x *= scale[:,None,None]
        return x.reshape(-1,x.shape[2])
    return rows(a),rows(b)


def radiate(k,center,degree,r,pol,a,tx):
    ell,_ = orders(degree)
    _,x,b = vectors(r,degree)
    m = np.concatenate([x*(1j)**(ell+1),b*(1j)**ell],axis=2)
    receive = pol@m
    q = a[:m.shape[2]].reshape(m.shape[2],-1,2)
    phase = np.exp(1j*k*(r@center))/k
    f = (np.einsum('lpm,mlq->lpq',receive,q) if tx is None else receive@q[:,0])
    return (phase[:,None,None]*f)[:,[0,1,0,1],[0,1,1,0]]


def solve(shape,load,ghz,az,el,degree,*,tx=None,extra=3,probe=None):
    """Overdetermine the boundary. Return all complex amplitudes and held-out trace errors."""
    k = 2.e9*np.pi*ghz/C0
    r,v,h = looks_of(np.asarray(az),np.asarray(el))
    pol = np.stack([v,h],axis=1)
    if tx is not None:
        send,a,b = looks_of(np.array([tx[0]]),np.array([tx[1]]))
        source = np.stack([a,b],axis=1)
    else:
        send,source = r,pol
    grid = degree+extra
    a,b = system(shape,k,load,degree,grid,send,source)
    rows,cols = a.shape
    norm = np.linalg.norm(a,axis=0)
    if not np.isfinite(norm).all() or norm.min()<=0. or cols>=rows:
        raise ValueError('Singular or underdetermined test problem')
    a /= norm
    # A QR solve avoids normal equations in the stressed high-order runs.
    coef,_,rank,_ = lstsq(a,b,cond=1.e-13,lapack_driver='gelsy',overwrite_a=True,overwrite_b=True)
    if rank!=cols:
        raise ValueError('Insufficient independent spherical waves')
    coef /= norm[:,None]
    del a,b
    f = radiate(k,shape.center,degree,r,pol,coef,tx)
    z,y = system(shape,k,load,degree,grid+1,send,source,True)
    res = z@coef-y
    obs = dict(max_trace=float(abs(res).max()),
               rms_trace=float(np.linalg.norm(res)/np.linalg.norm(y)),rows=rows,cols=cols)
    if probe is not None:
        probe(k,send,source,coef)
    return f,obs
