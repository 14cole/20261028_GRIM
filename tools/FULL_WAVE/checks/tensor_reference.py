"""A family of varying full tensors with independently known exterior fields.

Start in a virtual sphere with radial and tangential material values
b0 + b2 r^2, using radius one. Pull both tensors back under an interior
diffeomorphism that is exactly the identity at the surface. This generates
off-diagonal entries and breaks the apparent symmetry in physical space.
The same virtual field must result in every case.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import spherical_jn,spherical_yn

from orchestration.checks.full_wave.bodies import C0,looks_of


@dataclass(frozen=True)
class Profile:
    # Isotropic center, quadratic radial and tangential increments.
    eps: tuple
    mu: tuple


PROFILES = {
    'air':Profile((1.,0.,0.),(1.,0.,0.)),
    'constant':Profile((2.25-.08j,0.,0.),(1.18-.035j,0.,0.)),
    'radial':Profile((1.85-.09j,-.35-.015j,.72-.025j),
                     (1.16-.033j,.31-.065j,-.07-.015j)),
    'contrast':Profile((3.2-.06j,1.06-.05j,-.35-.18j),
                       (1.27-.04j,-.18-.02j,.18-.03j)),
}
SHIFTS = {'none':(0.,0.,0.),'linear':(.12,-.09,.078),'smooth':(-.084,.131,.19)}
R = .10
CENTER = np.array([.037,-.083,.024])


def mapping(u,kind):
    a = np.array(SHIFTS[kind])
    s = 1.-np.einsum('pi,pi->p',u,u)
    g = -2.*u
    if kind=='smooth':
        g *= 2*s[:,None]
        s **= 2
    y = u+s[:,None]*a
    det = 1.+g@a
    if np.any(det<=0.):
        raise ValueError('The coordinate transform folded')
    inv = np.eye(3)-a[None,:,None]*g[:,None,:]/det[:,None,None]
    return y,det,inv


def material(law,kind,radius=R,center=CENTER):
    b0,br,bt = law
    def evaluate(points,ghz):
        u = (points-center)/radius
        # Extend the interior law to cut-cell centers just outside.
        # Keep it constant along the outward normal for that extension.
        u /= np.maximum(1.,np.linalg.norm(u,axis=1))[:,None]
        y,det,j = mapping(u,kind)
        s = b0+bt*np.einsum('pi,pi->p',y,y)
        tensor = s[:,None,None]*np.eye(3)+(br-bt)*y[:,:,None]*y[:,None,:]
        return det[:,None,None]*(j@tensor@j.transpose(0,2,1))
    return evaluate


def state(x,n,p,q,tolerance):
    """Propagate two regular states per order, scaled to avoid small powers."""
    b0,br,bt = p
    c0,_,ct = q
    def ode(t,z):
        a,b = z.reshape(2,-1)
        s = t*t
        da = (b0+bt*s)*b-(n+1)*a
        db = (n*(n+1)/(b0+br*s)-x*x*s*(c0+ct*s))*a-n*b
        return np.r_[da,db]/t
    start = np.r_[np.ones_like(n),(n+1)/b0].astype(complex)
    ivp = solve_ivp(ode,(1.e-5,1.),start,method='DOP853',rtol=tolerance,atol=tolerance*.05,t_eval=[1.])
    if not ivp.success:
        raise ValueError('Radial initial value solve failed')
    y,v = ivp.y[:,-1].reshape(2,-1)
    return x*y,v


def coefficients(profile,x,degree=20,tolerance=1.e-11,*,analytic=False,metal=False):
    """Exterior regular minus coefficient times the outgoing Riccati-Hankel."""
    n = np.arange(1,degree+1)
    def regular(z):
        a = z*spherical_jn(n,z)
        return a,z*spherical_jn(n-1,z)-n*a/z
    j,dj = regular(x)
    h = j-1j*x*spherical_yn(n,x)
    dh = x*(spherical_jn(n-1,x)-1j*spherical_yn(n-1,x))-n*h/x
    if metal:
        return dj/dh,j/h
    def solve(p,q):
        if analytic:
            if any(p[1:]+q[1:]):
                raise ValueError('Bessel check requires a constant virtual material')
            index = np.sqrt(complex(p[0]*q[0]))
            a,b = regular(index*x)
            b *= index/p[0]
        else:
            a,b = state(x,n,p,q,tolerance)
        return (j*b-dj*a)/(h*b-dh*a)
    return solve(profile.eps,profile.mu),solve(profile.mu,profile.eps)


def pattern(coeff,k,az,el,tx=None,center=CENTER):
    """All four radar-frame complex amplitudes in meters, paired look axes."""
    tm,te = coeff
    r,v,h = looks_of(np.asarray(az),np.asarray(el))
    rx = np.stack([v,h],axis=1)
    send,src = r,rx
    if tx is not None:
        send,v,h = looks_of(np.array([tx[0]]),np.array([tx[1]]))
        src = np.stack([v,h],axis=1)
    incident = -send
    cosine = np.clip(np.sum(incident*r,axis=1),-1.,1.)
    perp = np.cross(incident,r)
    length = np.linalg.norm(perp,axis=1)
    special = length<1.e-12
    perp[special] = np.broadcast_to(src[:,0],perp.shape)[special]
    perp[~special] /= length[~special,None]
    par_in,par_out = np.cross(perp,incident),np.cross(perp,r)
    def dyad(left,right):
        return (rx@left[:,:,None])@(right[:,None,:]@src.transpose(0,2,1))
    pi0,pi = np.zeros(len(r)),np.ones(len(r))
    s_perp,s_par = 0j,0j
    for n,(a,b) in enumerate(zip(tm,te,strict=True),1):
        tau = n*cosine*pi-(n+1)*pi0
        weight = (2*n+1)/(n*(n+1))
        s_perp += weight*(a*pi+b*tau)
        s_par += weight*(b*pi+a*tau)
        pi0,pi = pi,((2*n+1)*cosine*pi-(n+1)*pi0)/n
    f = (s_perp[:,None,None]*dyad(perp,perp)+s_par[:,None,None]*dyad(par_out,par_in))/(1j*k)
    f *= np.exp(1j*k*((send+r)@center))[:,None,None]
    return f[:,[0,1,0,1],[0,1,1,0]]


def fields(name,ghz,az,el,tx=None,*,radius=R,center=CENTER,**kw):
    k = 2*np.pi*ghz*1e9/C0
    coeff = coefficients(PROFILES[name],k*radius,**kw)
    return pattern(coeff,k,az,el,tx,center)
