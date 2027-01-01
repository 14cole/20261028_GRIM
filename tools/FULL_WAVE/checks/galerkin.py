"""Cartesian pulse Galerkin prototype. Differentiate the triangular weights."""
from functools import lru_cache
from itertools import product
import numpy as np
from scipy.special import roots_legendre

from fullwave.volume import _dynamic,kernel as collocation


def quadrature(order,dim,singular=False):
    u,w = roots_legendre(order)
    u = .5*(1.+u)
    w = .5*w
    p = np.array(np.meshgrid(*([u]*dim))).reshape(dim,-1).T
    wt = np.prod(np.array(np.meshgrid(*([w]*dim))).reshape(dim,-1),axis=0)
    if not singular:
        return p,wt
    # Split a square (cube) at the singular corner into triangles
    # (pyramids). The radial Jacobian cancels the Green singularity.
    p[:,1:] *= p[:,:1]
    wt *= p[:,0]**(dim-1)
    return np.concatenate([np.roll(p,i,axis=1) for i in range(dim)]),np.tile(wt,dim)


def green(square,k):
    r = np.sqrt(square)
    return np.exp(-1j*k*r)/(4*np.pi*r)


def moments(x,k,order):
    """Return scalar, gradient and Hessian of the convolved Green function."""
    x = np.asarray(x,float)
    if np.min(x)<0 or np.any(x!=np.rint(x)):
        raise ValueError('Use nonnegative integer offsets')
    p,w = quadrature(order,3)
    ps,ws = quadrature(order,3,True)
    scalar = np.zeros(len(x),complex)
    grad = np.zeros_like(x,complex)
    hessian = np.zeros((len(x),3,3),complex)
    for signs in product((-1.,1.),repeat=3):
        s = np.array(signs)
        singular = np.all((x==0)|(x==-s),axis=1)
        for mask,u,wt in ((~singular,p,w),(singular,ps,ws)):
            if not np.any(mask):
                continue
            xi = x[mask]
            if u is ps:
                y = np.where((xi==0)[:,None,:],u,1.-u)
                g = green(np.sum(u*u,axis=1),k)[None,:]*wt
            else:
                y = u[None,:,:]
                z = xi[:,None,:]+s*y
                g = green(np.sum(z*z,axis=2),k)*wt
            hat = 1.-y
            scalar[mask] += (g*np.prod(hat,axis=2)).sum(1)
            for i in range(3):
                j,l = (i+1)%3,(i+2)%3
                grad[mask,i] += s[i]*(g*hat[:,:,j]*hat[:,:,l]).sum(1)
                hessian[mask,j,l] += s[j]*s[l]*(g*hat[:,:,i]).sum(1)
    # The diagonal uses the distributional second derivative of a
    # triangular pulse. This automatically includes the self term.
    p,w = quadrature(order,2)
    ps,ws = quadrature(order,2,True)
    for i in range(3):
        j,l = (i+1)%3,(i+2)%3
        hessian[:,l,j] = hessian[:,j,l]
        a = x[:,[j,l]]
        for signs in product((-1.,1.),repeat=2):
            s = np.asarray(signs)
            z = a[:,None,:]+p*s
            radius = np.sum(z*z,axis=2)
            weight = w*np.prod(1.-p,axis=1)
            touch = np.all((a==0)|(a==-s),axis=1)
            for shift,coeff in ((-1,1),(0,-2),(1,1)):
                b = x[:,i]+shift
                g = green(radius+b[:,None]**2,k)@weight
                mask = touch&(b==0)
                if mask.any():
                    y = np.where((a[mask]==0)[:,None,:],ps,1.-ps)
                    f = green(np.sum(ps*ps,axis=1),k)*ws
                    g[mask] = np.prod(1.-y,axis=2)@f
                hessian[:,i,i] += coeff*g
    return scalar,grad,hessian


def exact(x,k,order):
    value,g,h = moments(x,k,order)
    return h+(k*k*value)[:,None,None]*np.eye(3),-1j*k*g


@lru_cache(maxsize=4)
def table(k,depth,order):
    m = depth+1
    x = np.indices((m,m,m)).reshape(3,-1).T
    a,c = exact(x,k,order)
    return a.reshape(m,m,m,3,3),c.reshape(m,m,m,3)


def factor(k):
    # Angular average of the squared transform of a cell through
    # fourth order. Keep the entire direction dependence in radiation.
    return 1-k*k/12+11*k**4/3600


def product_kernel(x,kd,method='cell',order=8,depth=3):
    if method=='center':
        return collocation(x,kd)
    near = np.max(abs(x),axis=1)<=depth
    if method=='scaled':
        t,c = collocation(x,kd)
        far = np.max(abs(x),axis=1)>3
        t[far] *= factor(kd)
        c[far] *= factor(kd)
        return t,c
    if method=='radiation':
        # Only change the anti-Hermitian part of the propagation.
        t,c = collocation(x,kd)
        nz = np.any(x!=0,axis=1)
        point,curl = _dynamic(x[nz],kd)
        t.imag[nz] = factor(kd)*point.imag
        t.imag[~nz] = -factor(kd)*kd**3*np.eye(3)/(6*np.pi)
        c.real[nz] = factor(kd)*curl.real
        c.real[~nz] = 0.
        return t,c
    if method!='cell':
        raise ValueError(method)
    t,c = np.empty((len(x),3,3),complex),np.empty_like(x,complex)
    if np.any(near):
        a,b = table(kd,depth,order)
        y = x[near]
        index = tuple(abs(y).astype(int).T)
        s = np.sign(y)
        t[near] = a[index]*np.where(np.eye(3,dtype=bool),1.,s[:,:,None]*s[:,None,:])
        c[near] = b[index]*s
    f = factor(kd)
    d,h = _dynamic(x[~near],kd)
    t[~near],c[~near] = d*f,h*f
    return t,c
