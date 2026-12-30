"""Partial-wave backscatter from concentric materials on PEC. No GHOST imports."""
from pathlib import Path
import sys
import numpy as np
from scipy.special import spherical_jn, spherical_yn
from scipy.optimize import brentq
A=.05
LIGHT=299792458.
CTM=brentq(lambda x:spherical_jn(1,x)+x*spherical_jn(1,x,derivative=True),2.4,3.2)
CTE=brentq(lambda x:spherical_jn(1,x),4.2,4.8)
def sphere(x,layers=(),order=32):
    """layers are (relative outer radius, epsilon, mu) ordered from core out.
    Radius is the length unit. x is outer size parameter. Core is 0.6 if coated."""
    ell=np.arange(1,order+1)
    def column(f,r,m,q):
        z=x*r*m
        p=f(ell,z)
        return z*p, m*(p+z*f(ell,z,True))/q
    a,b=column(spherical_jn,1.,1.,1.)
    c,d=column(spherical_yn,1.,1.,1.)
    def scatter(electric):
        r=.6
        u,v=(1.,0.) if electric else (0.,1.)
        for s,eps,mu in layers:
            m=np.sqrt(complex(eps*mu))
            q=eps if electric else mu
            j,jp=column(spherical_jn,r,m,q)
            y,yp=column(spherical_yn,r,m,q)
            # Invert basis at inner face. Common determinant cancels on normalization.
            p=yp*u-y*v
            t=j*v-jp*u
            j,jp=column(spherical_jn,s,m,q)
            y,yp=column(spherical_yn,s,m,q)
            u,v=j*p+y*t,jp*p+yp*t
            n=np.hypot(abs(u),abs(v))
            u,v=u/n,v/n
            r=s
        return (b*u-a*v)/((b-1j*d)*u-(a-1j*c)*v)
    return A*.5j/x*np.sum((-1.)**ell*(2*ell+1)*(scatter(True)-scatter(False)))
def shell(delta=0.,loss=False,split=False,outer_mu=2.):
    e=4-(.04j if loss else 0)
    return ([(.7,e,1.)] if split else [])+[(.8,e,1.),(1.,e/outer_mu+delta,outer_mu)]
def weakest():
    return min([round(1.+.02*i,2) for i in range(201)],key=lambda x:abs(sphere(x,shell())))
def check():
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'round'))
    from reference import mie
    print('TM TE minimum',CTM,CTE,weakest())
    for k in [1.2,2.74,CTM,CTE,4.5,weakest()]:
        ref=A*mie(k*.6,1.,1.,core=1.)*.6
        air=sphere(k,[(.8,1.,1.),(1.,1.,1.)])
        coat=A*mie(k,3.6-.12j,1.7-.33j,core=.6)
        other=sphere(k,[(s,3.6-.12j,1.7-.33j) for s in [.7,.8,1.]])
        plain=sphere(k);metal=A*mie(k,1.,1.,core=1.)
        checks=[abs(plain/metal-1),abs(air/ref-1),abs(other/coat-1),abs(sphere(k,shell())/sphere(k,shell(split=True))-1)]
        assert max(checks)<1e-9
        print(k,'PEC, air, uniform, split',*checks)
    z=[sphere(x) for x in (.05,.025,.0125)]
    for x,v in zip((.05,.025,.0125),z):print('PEC Rayleigh',x,abs(abs(v)/(1.5*x*x*A)-1))
    assert abs(abs(z[-1])/(1.5*.0125**2*A)-1)<1e-4
if __name__=='__main__':check()
