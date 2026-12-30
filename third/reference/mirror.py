"""Hemispheres on an infinite PEC plane by exact image continuation.

Fields are in free-space wavelengths, positive time, radar co-polar axes.
Call mirror(theta_deg, outer_radius, metal_radius, relative_eps, relative_mu).
core=outer is PEC, core=0 is homogeneous material. See README.md for derivation.
"""
import numpy as np
from scipy.special import eval_jacobi, eval_legendre, jv, hankel2

K = 2*np.pi

def _radial(fun, ell, z):
    """Riccati radial functions and derivatives with respect to the argument."""
    scale = np.sqrt(np.pi*z/2)
    u = scale*fun(ell+.5,z)
    return u, scale*fun(ell-.5,z) - (ell/z)*u

def order(radius):
    x=K*radius
    return int(np.ceil(x + 4.5*np.cbrt(x) + 10))

def coefficients(outer,core,eps=1,mu=1,n=None):
    """Each outside radial field is incident psi minus coefficient times outgoing zeta."""
    if not (0 <= core <= outer and outer>0):raise ValueError('Invalid radii')
    ell=np.arange(1,1+(n if n is not None else order(outer)))
    x=K*outer
    psi,dpsi=_radial(jv,ell,x)
    zet,dzet=_radial(hankel2,ell,x)
    if core==outer:return dpsi/dzet,psi/zet
    m=np.sqrt(complex(eps*mu))
    if m.imag>0:m=-m
    # Write radial solution in the layer as psi(mx)-t*zeta(mx). Outgoing
    # waves use hankel2 directly to preserve exponentially small components.
    j,dj=_radial(jv,ell,m*x)
    if core:
        h,dh=_radial(hankel2,ell,m*x)
        p,dp=_radial(jv,ell,m*K*core)
        z,dz=_radial(hankel2,ell,m*K*core)
    ans=[]
    for electric,q in [(True,eps),(False,mu)]:
        if core:
            t=dp/dz if electric else p/z
            u,du=j-t*h,dj-t*dh
        else:
            u,du=j,dj
        v=m*du/q
        ans.append((u*dpsi-v*psi)/(u*dzet-v*zet))
    return tuple(ans)

def mirror(theta,outer,core,eps=1,mu=1,n=None):
    """theta is a vector of degrees from the normal. Return [VV, HH] complex."""
    theta=np.atleast_1d(np.asarray(theta,float))
    if theta.ndim!=1 or np.any((theta<0)|(theta>90)):raise ValueError('Aspects must be in 0..90')
    a,b=coefficients(outer,core,eps,mu,n)
    ell=np.arange(1,len(a)+1)[:,None]
    c=np.r_[-1.,np.cos(np.deg2rad(2*theta))][None,:]
    # Angular basis: P'_ell(c), ell(ell+1)*P_ell(c) - c*P'_ell(c).
    pi=(ell+1)*eval_jacobi(ell-1,1,1,c)/2
    tau=ell*(ell+1)*eval_legendre(ell,c)-c*pi
    w=(2*ell+1)/(ell*(ell+1))
    sVV=np.sum(w*(a[:,None]*tau+b[:,None]*pi),axis=0)
    sHH=np.sum(w*(a[:,None]*pi+b[:,None]*tau),axis=0)
    return 1j/K*np.stack([sVV[0]+sVV[1:],sHH[1:]-sHH[0]])
