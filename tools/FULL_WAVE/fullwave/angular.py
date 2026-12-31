"""Sample and check a smooth direction pattern in a rotating tangent frame."""
from __future__ import annotations

import numpy as np
from scipy.fft import fft2, fftfreq
from .topology import check, norm


def bandwidth(z):
    # A plane wave from a point at radius R has angular Fourier
    # coefficients J_n(k R). Include headroom for the transition region
    # and the polynomial directional factors of the testing and radiation.
    return int(np.ceil(z+5.5*np.cbrt(z)+12))


def tangent(axis, theta, phi):
    """Unit vectors and a continuous, 2 pi periodic tangent basis on the torus."""
    u,v = (axis+1)%3,(axis+2)%3
    ct,st = np.cos(theta),np.sin(theta)
    cp,sp = np.cos(phi),np.sin(phi)
    r = np.empty((len(theta),3))
    r[:,axis],r[:,u],r[:,v] = ct,st*cp,st*sp
    pol = np.zeros((len(theta),2,3))
    pol[:,0,axis],pol[:,0,u],pol[:,0,v] = -st,ct*cp,ct*sp
    pol[:,1,u],pol[:,1,v] = -sp,cp
    return r,pol


def spherical_grid(points,k,g):
    x = points-g.center
    u,v = (g.axis+1)%3,(g.axis+2)%3
    rt = np.hypot(x[:,u],x[:,v]).max()
    # In a co-rotating frame the pattern repeats after one physical
    # wedge. All azimuthal harmonics except multiples of count vanish.
    return 2*bandwidth(2*k*norm(x).max())+1, 2*(bandwidth(2*k*rt)//g.count)+1


def sample_modes(points,k,g,r,pol,evaluate,stats,cancel):
    """Interpolate one closed cyclic target, retaining exact direct fallback."""
    nt,np_ = spherical_grid(points,k,g)
    n = nt*np_
    hold = 17
    if n+hold>=.8*len(r):
        return evaluate(r,pol),len(r)
    theta,phi = np.meshgrid(2*np.pi*np.arange(nt)/nt,
                             2*np.pi*np.arange(np_)/(np_*g.count),indexing='ij')
    d,e = tangent(g.axis,theta.ravel(),phi.ravel())
    u,v = (g.axis+1)%3,(g.axis+2)%3
    theta = np.arctan2(np.hypot(r[:,u],r[:,v]),r[:,g.axis])
    phi = np.arctan2(r[:,v],r[:,u])
    # Check actual requested samples throughout the polar range, including
    # its extremes, in the requested polarization convention.
    index = np.argsort(theta)[np.linspace(0,len(r)-1,hold,dtype=int)]
    values = evaluate(np.vstack([d,r[index]]),np.vstack([e,pol[index]]))
    centered = values[:n]*np.exp(-2j*k*(d@g.center))[:,None,None]
    coeff = fft2(centered.reshape(nt,np_,4),axes=(0,1),norm='forward')
    kt = fftfreq(nt,1/nt)
    kp = fftfreq(np_,1/np_)*g.count
    out = np.empty((len(r),2,2),complex)
    for start in range(0,len(r),512):
        check(cancel)
        part = slice(start,start+512)
        th,ph = theta[part],phi[part]
        t = np.exp(1j*th[:,None]*kt)
        p = np.exp(1j*ph[:,None]*kp)
        z = t@coeff.reshape(nt,-1)
        z = np.einsum('ij,ijc->ic',p,z.reshape(len(t),np_,4)).reshape(-1,2,2)
        turn = pol[part]@tangent(g.axis,th,ph)[1].transpose(0,2,1)
        phase = np.exp(2j*k*(r[part]@g.center))
        out[part] = turn@z@turn.transpose(0,2,1)*phase[:,None,None]
    ref = values[n:]
    peak = float(max(abs(values).max(),1.e-100))
    error = abs(out[index]-ref)
    relative = float(np.max(error/np.maximum(abs(ref),1.e-4*peak)))
    failed = not (relative<1.e-5 and np.max(error)<1.e-8*peak and np.isfinite(out).all())
    stats.angular = dict(samples=n,theta=nt,phi=np_,held_out=hold,fallback=failed,
                         relative_peak=float(error.max()/peak),relative_floor=relative)
    if failed:
        return evaluate(r,pol),n+hold+len(r)
    return out,n+hold
