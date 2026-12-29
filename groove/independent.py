"""Circular-sector PEC recess, scalar positive-time convention. SI units and GHz.
The unknowns are waveguide coefficients on the unit mouth coordinate s.
No GHOST imports and no use of its power, Gegenbauer or recurrence code.
"""
from functools import lru_cache
import numpy as np
from scipy import special as sp
from scipy.integrate import solve_ivp
from scipy.linalg import solve

R=.05
B=.04
F=3.
LOOKS=np.arange(-90,91,30)
EPS=3.1-.09j
HALF=.0203
INTEGER=np.pi/40
K=2*np.pi*F*1e9/299792458.

def radial(nu,eps,hard,b=B,r=R,k=K):
    """Dimensionless r*f'/f of each groove mode."""
    L=np.log(r/b)
    z2=eps*(r*k)**2
    if nu*L>24:
        # Recess floor contribution is exponentially weak for these orders.
        c=0j
        for j in range(24,0,-1):
            c=z2/(2*(nu+j)-c)
        return nu-c
    # Integrate the actual floor problem in log radius, scaling both states.
    def rhs(s,y):
        u,v=y
        return [v-nu*u,(nu**2-eps*(k*b)**2*np.exp(2*s))*u-nu*v]
    f=solve_ivp(rhs,[0,L],[1.+0j,0j] if hard else [0j,1.+0j],
                method='DOP853',rtol=2e-12,atol=2e-14)
    assert f.success
    u,v=f.y[:,-1]
    return v/u

def outgoing(n,x):
    """Dimensionless x H'_n/H_n. Direct small orders and evanescent tail fraction."""
    n=np.asarray(n)
    v=np.zeros(len(n),complex)
    small=n<64
    m=n[small]
    v[small]=x*sp.h2vp(m,x)/sp.hankel2(m,x)
    m=n[~small]
    c=0.
    for j in range(12,0,-1):
        c=x*x/(2*(m-j)-c)
    v[~small]=c-m
    return v

def basis(m,tw,hard):
    """Integral of normalized waveguide mode times exp(i tw (s-1/2)) over s in [0,1]."""
    m=np.asarray(m)[:,None]
    a=np.sinc((tw/np.pi+m)/2)*1j**(m%4)
    b=np.sinc((tw/np.pi-m)/2)*(-1j)**(m%4)
    return ((a+b)/np.where(m==0,2.,np.sqrt(2.)) if hard else (a-b)/(1j*np.sqrt(2.)))

@lru_cache(maxsize=8)
def maps(half,N,M,r=R,k=K):
    """Project exterior Dirichlet to Neumann and Neumann to Dirichlet.
    Pair opposite azimuthal harmonics. Divide differences sum the Cauchy Gram
    matrix outside resonant nodes. Direct sinc projections treat resonant nodes.
    """
    W=2*half
    n=np.arange(M+1)
    d=outgoing(n,k*r)/r
    t=n*W
    w=W/np.pi*np.where(n==0,.5,1.)
    out=[]
    for hard in [False,True]:
        weight=w/d if hard else w*d
        full=np.zeros((N+1,N+1),complex)
        for parity in [0,1]:
            m=np.arange(parity,N+1,2)
            if not hard:
                m=m[m>0]
            # All n close to a singular denominator are handled separately.
            near=(np.abs(t/np.pi-np.round(t/np.pi))<.008)&(t/np.pi<N+1)
            T=basis(m,t[near],hard)
            val=(T*weight[near])@T.conj().T
            x=(m*np.pi)**2
            z=4*(np.sin(t/2) if parity==0 else np.cos(t/2))**2
            y=weight*z*(t*t if hard else 1.)
            y=y[~near].real
            # Keep all imaginary terms in the direct projection below.
            coeff=np.zeros(len(m))
            diag=np.zeros(len(m))
            t2=t[~near]**2
            for i in range(0,len(t2),8192):
                a=1./(x[:,None]-t2[i:i+8192])
                coeff+=a@y[i:i+8192]
                diag+=(a*a)@y[i:i+8192]
            denominator=x[None,:]-x[:,None]
            np.fill_diagonal(denominator,1.)
            mat=(coeff[:,None]-coeff[None,:])/denominator
            np.fill_diagonal(mat,diag)
            p=np.where(m==0,1.,np.sqrt(2.))*(1 if hard else m*np.pi)
            val+=mat*p[:,None]*p
            idx=(~near)&(n<64)
            T=basis(m,t[idx],hard)
            val+=1j*((T*weight[idx].imag)@T.conj().T)
            full[np.ix_(m,m)]=val
        out.append(full)
    return out

def solve_case(half,eps,pol,N=96,M=180000,b=B,r=R,k=K,angles=LOOKS,pool=None,fault=False):
    hard=pol=='VV'
    D=maps(half,pool or N,M,r,k)[int(hard)]
    m=np.arange(0 if hard else 1,N+1)
    v=np.array([radial(j*np.pi/(2*half),eps,hard,b,r,k) for j in m])/r
    interior=eps/v if hard else v
    if fault:
        interior*=1.01
    A=np.diag(interior)-D[np.ix_(m,m)]
    n=np.arange(-36,37)
    look=np.deg2rad(angles)
    T=basis(m,2*half*n,hard)
    H=sp.h2vp(n,k*r)*k if hard else sp.hankel2(n,k*r)
    inc=(1j**(n%4)/H)[:,None]*np.exp(-1j*n[:,None]*look)
    rhs=(T@inc)*(-1 if hard else 1)*2j/(np.pi*r)
    x=solve(A,rhs)
    far=T.conj().T@x*half/np.pi
    return -4j*np.sum(far*inc[::-1],axis=0)

def shape(half,pol,r=R,k=K,angles=LOOKS):
    """First variation per meter recession of a PEC arc at the intact radius."""
    n=np.arange(-36,37)
    look=np.deg2rad(angles)
    x,w=sp.roots_legendre(64)
    E=np.exp(1j*half*x[:,None]*n)
    H=sp.h2vp(n,k*r)*k if pol=='VV' else sp.hankel2(n,k*r)
    B=(1j**(n%4)/H)[:,None]*np.exp(-1j*n[:,None]*look)
    u=E@B
    if pol=='VV':
        g=E@(1j*n[:,None]*B)
        product=k*k*u*u-g*g/r**2
    else:
        product=u*u
    return 4*half/(np.pi**2*r)*(w@product)
