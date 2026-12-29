"""Exact cylindrical waves for a PEC core and a uniform coating."""
import numpy as np
from scipy.special import jv,jvp,yv,yvp,hankel2,h2vp


def exact(x,ratio,eps,mu,pol,order=26):
    # x = k0 a and ratio = b/a, outer radius a and PEC core radius b.
    m = np.arange(order+1)
    g = np.sqrt(eps*mu+0j)
    t = g*x*ratio
    # y0 J_m(g k r) - j0 Y_m(g k r) vanishes (HH) or has zero derivative (VV) at core.
    if pol=='HH':
        y0,j0,medium = yv(m,t),jv(m,t),mu
    else:
        y0,j0,medium = yvp(m,t),jvp(m,t),eps
    u = y0*jv(m,g*x)-j0*yv(m,g*x)
    v = g/medium*(y0*jvp(m,g*x)-j0*yvp(m,g*x))
    c = (v*jv(m,x)-u*jvp(m,x))/(u*h2vp(m,x)-v*hankel2(m,x))
    return -4j*np.dot(np.where(m==0,1,2)*(-1.)**m,c)


def pec(x,pol,order=26):
    m = np.arange(order+1)
    j,h = (jv,hankel2) if pol=='HH' else (jvp,h2vp)
    return 4j*np.dot(np.where(m==0,1,2)*(-1.)**m,j(m,x)/h(m,x))
