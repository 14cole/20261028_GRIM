"""A first variation about a grounded uniform slab. Free space wavelengths, exp(+iwt).
Pass radius, height and observation aspects from the normal in degrees.
Only a derivative about zero contrast is computed. See README for cautions.
"""
import numpy as np
from scipy.special import j1, roots_legendre
from scipy.optimize import root
K=2*np.pi

def _origin(theta,height,eps,mu,z,cross=False):
    """Field products under unit incidence, dual source at same (or mirrored) look.
    E dot E and -(eta0 H) dot (eta0 H), each with [channel, aspect, z] axes.
    No complex conjugation. Lateral phase excluded.
    """
    s=np.sin(np.deg2rad(theta))[:,None]
    c=np.cos(np.deg2rad(theta))[:,None]
    c[theta==90.]=0.0
    q=np.sqrt(complex(eps*mu)-s*s)
    w=K*q*(height+z[None,:])
    ct,st=np.cos(K*q*height),1j*np.sin(K*q*height)
    C,S=np.cos(w),1j*np.sin(w)
    # PEC forces tangential E to vanish at z=-height.
    # TE incidence has E_y=1. TM incidence has E_x=cos(theta).
    tm=2*c/(st+c*(eps/q)*ct)
    te=2*c/(c*st+(q/mu)*ct)
    ex=tm*S
    hy=-(eps/q)*tm*C
    ey=te*S
    hx=(q/mu)*te*C
    # z components have opposite signs for the specular dual source.
    sign=-1 if cross else 1
    return (np.stack([ex**2+sign*(s*hy/eps)**2,ey**2]),
           -np.stack([hy**2,hx**2+sign*(s*ey/mu)**2]))

def _integral(theta,height,eps,mu,deps,dmu,top,bottom,n,cross=False):
    nodes,weights=roots_legendre(n)
    h=(top-bottom)*.5
    z=(top+bottom)*.5+h*nodes
    E,H=_origin(theta,height,eps,mu,z,cross=cross)
    return ((deps*E+dmu*H)@weights)*h

def plug(theta,radius,height,eps,mu=1,deps=1,dmu=0,top=0,bottom=None,n=32):
    """First-order monostatic f in wavelengths, [VV,HH]. At the top z=0.
    media are (eps,mu) in the slab, grounded at -height.
    Perturbed cylinder occupies (bottom,top), default the whole depth.
    Returned value is the derivative wrt t for parameters
    (eps+t*deps,mu+t*dmu) at t=0, including the supplied deps and dmu.
    """
    theta=np.atleast_1d(np.asarray(theta,float))
    if bottom is None:bottom=-height
    if not (-height<=bottom<top<=0) or radius<=0:raise ValueError('invalid geometry')
    f=_integral(theta,height,eps,mu,deps,dmu,top,bottom,n)
    arg=2*K*radius*np.sin(np.deg2rad(theta))
    aperture=np.pi*radius**2*np.divide(2*j1(arg),arg,out=np.ones_like(arg),where=arg!=0)
    return (K*K/(4*np.pi))*aperture*f

def tm_thickness(neff,eps,mu=1):
    """Fundamental grounded-slab TM mode. Real lossless inputs only."""
    q=np.sqrt(eps*mu-neff**2);a=np.sqrt(neff**2-1)
    return np.arctan(eps*a/q)/(K*q)

def tm_dispersion(neff,height,eps,mu=1):
    q=np.sqrt(complex(eps*mu-neff**2));a=np.sqrt(complex(neff**2-1))
    return q*np.sin(K*q*height)/eps-a*np.cos(K*q*height)

def tm_mode(height,eps,mu=1,guess=1.5):
    """Complex beta/k0 near guess, using the decaying exterior branch."""
    def fun(v):
        z=tm_dispersion(complex(*v),height,eps,mu)
        return z.real,z.imag
    f=root(fun,[np.real(guess),np.imag(guess)],tol=1e-12)
    if np.linalg.norm(f.fun)>1.e-10:raise ValueError(f.message)
    return complex(*f.x)
