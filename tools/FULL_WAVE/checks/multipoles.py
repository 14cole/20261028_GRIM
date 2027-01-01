"""Independent outgoing-vector-spherical-wave translation by surface projection.

Prescribed, mutually disjoint spheres only. No triangle geometry, basis,
quadrature or far-field code from the 3-D production solver is used. Field
phases refer to the origin. Verify convergence by raising both the maximum
degree and the tensor product surface rule.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy import special,linalg
from orchestration.checks.full_wave.bodies import C0,looks_of

ETA = 376.730313668


@dataclass
class Ball:
    center: tuple
    radius: float
    # None for a perfect or impedance metal. A tuple specifies eps and mu.
    medium: tuple | None = None
    impedance: complex = 0j


@lru_cache(None)
def orders(degree):
    ell = np.repeat(np.arange(1,degree+1),2*np.arange(1,degree+1)+1)
    m = np.concatenate([np.arange(-l,l+1) for l in range(1,degree+1)])
    return ell,m


def vectors(directions,degree):
    """Y, n cross grad_s Y, and grad_s Y. Use angular momentum at poles."""
    ell,m = orders(degree)
    theta = np.arccos(np.clip(directions[:,2],-1.,1.))[:,None]
    phi = np.arctan2(directions[:,1],directions[:,0])[:,None]
    if hasattr(special,'sph_harm_y'):
        y = special.sph_harm_y(ell,m,theta,phi)
    else:
        y = special.sph_harm(m,ell,phi,theta)
    norm = np.sqrt(ell*(ell+1.))
    up = np.roll(y,-1,axis=1)*np.sqrt((ell-m)*(ell+m+1.))
    down = np.roll(y,1,axis=1)*np.sqrt((ell+m)*(ell-m+1.))
    x = np.stack([.5j*(up+down),.5*(up-down),1j*y*m],axis=1)/norm
    s = np.cross(x,directions[:,:,None],axisa=1,axisb=1,axisc=1)
    return y,x,s


def radial(degree,u,outgoing):
    order = np.arange(1,degree+2)
    arg = np.asarray(u)[...,None]
    z = special.spherical_jn(order,arg)
    if outgoing:
        z = z-1j*special.spherical_yn(order,arg)
    ell = order[:-1]
    h = z[...,:-1]
    return h,(ell+1)*h/arg-z[...,1:]


def response(ball,k,degree):
    """Ratio of scattered to exciting tangential E in each regular mode."""
    ell = orders(degree)[0]-1
    if ball.medium is None and ball.impedance==0:
        return -np.ones(2*len(ell))
    a = k*ball.radius
    j,dj = radial(degree,a,False)
    h,dh = radial(degree,a,True)
    if min(abs(j).min(),abs(dj).min())<1.e-25:
        raise ValueError('Unreliable regular tangential normalization')
    if ball.medium is None:
        z = ball.impedance/ETA
        te = -(1.+1j*z*dj/j)/(1.+1j*z*dh/h)
        tm = -(1.-1j*z*j/dj)/(1.-1j*z*h/dh)
    else:
        eps,mu = ball.medium
        index = np.sqrt(complex(eps*mu))
        u,du = radial(degree,index*a,False)
        rate = index/mu
        te = -(dj/j*u-rate*du)/(dh/h*u-rate*du)
        tm = -(j/dj*du-rate*u)/(h/dh*du-rate*u)
    return np.r_[te[ell],tm[ell]]


def radiating(offset,k,a,degree,far=False):
    """M and N normalized by their tangential traces at radius a."""
    ell = orders(degree)[0]
    r = np.linalg.norm(offset,axis=1)
    n = offset/r[:,None]
    y,x,s = vectors(n,degree)
    h,d = radial(degree,k*a,True)
    if far:
        x *= (1j)**(ell+1)/(k*h[ell-1])
        s *= (1j)**ell/(k*d[ell-1])
    else:
        rho = k*r
        p,q = radial(degree,rho,True)
        x *= (p/h)[:,None,ell-1]
        s *= (q/d)[:,None,ell-1]
        radial_e = (p/d)[:,ell-1]*y*np.sqrt(ell*(ell+1))/rho[:,None]
        s += radial_e[:,None,:]*n[:,:,None]
    return np.concatenate([x,s],axis=2)


def quadrature(num):
    t,w = np.polynomial.legendre.leggauss(num)
    phi = np.arange(2*num)*np.pi/num
    z = np.repeat(t,len(phi))
    xy = np.sqrt(1.-z*z)*np.exp(1j*np.tile(phi,num))
    return np.column_stack([xy.real,xy.imag,z]),np.repeat(w*np.pi/num,2*num)


def fields(balls,ghz,az,el,degree=10,extra=0,*,tx=None):
    k = 2.e9*np.pi*ghz/C0
    r,v,h = looks_of(np.asarray(az),np.asarray(el))
    pol = np.stack([v,h],axis=1)
    send,source = r,pol
    if tx is not None:
        send,v0,h0 = looks_of(np.array([tx[0]]),np.array([tx[1]]))
        source = np.stack([v0,h0],axis=1)
    n,w = quadrature(2*degree+4+extra)
    _,x,s = vectors(n,degree)
    trace = np.concatenate([x,s],axis=2)
    m = trace.shape[-1]
    project = (trace.conj()*w[:,None,None]).reshape(-1,m).T.copy()
    del x,s,trace
    a = np.eye(m*len(balls),dtype=complex)
    b = np.empty((len(balls)*m,len(send)*2),complex)
    sections = [slice(i*m,(i+1)*m) for i in range(len(balls))]
    for i,(target,sl) in enumerate(zip(balls,sections)):
        co = np.asarray(target.center)
        points = co+target.radius*n
        proj = project*response(target,k,degree)[:,None]
        for j,(src,sj) in enumerate(zip(balls,sections)):
            if i==j:
                continue
            if np.linalg.norm(co-src.center)<=target.radius+src.radius:
                raise ValueError('The vector multipole reference requires separated balls')
            off = radiating(points-src.center,k,src.radius,degree)
            a[sl,sj] = -(proj@off.reshape(-1,m))
            del off
        phase = np.exp(1j*k*(points@send.T))
        tested = np.stack([proj[:,j::3]@phase for j in range(3)],axis=2)
        b[sl] = np.einsum('mlj,lpj->mlp',tested,source).reshape(m,-1)
        del tested
    coeff = b if len(balls)==1 else linalg.solve(a,b)
    value = np.zeros((len(r),2,2),complex)
    for src,sl in zip(balls,sections):
        f = radiating(r,k,src.radius,degree,far=True)
        recv = pol@f
        phase = np.exp(1j*k*(r@np.asarray(src.center)))
        value += phase[:,None,None]*np.einsum('lpm,mlq->lpq',recv,coeff[sl].reshape(m,-1,2))
    return value[:,[0,1,0,1],[0,1,1,0]]
