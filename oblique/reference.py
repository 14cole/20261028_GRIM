"""Independent conical scattering in e^{-i omega t}, lengths in mm, magnetic field in E units.
The amplitude matrix multiplies exp(i*q*r-i*pi/4)/sqrt(2*pi*q*r).
TM electric field along projected +z, TE along z cross d (coming-from d).
"""
import numpy as np
import scipy.special as sp
from scipy.linalg import solve
from functools import lru_cache

K = 2*np.pi*10/299.792458
PHI = np.array([30.,60.,90.])
TILT = np.arange(0.,76.,5.)
LAYERS = {'resin':(3.4+.034j,1.),'absorber':(6.+1.5j,1.6+.45j)}
WIDTH = [1.,3.,6.,12.]
DEPTH = 2.
RADIUS = 5.  # outer edge radius
THICKNESS = [1.,2.]

def cylinder(k, t, er, mr, a=RADIUS, h=1., N=20, bare=False, fault=False):
    """Cylindrical separation, PEC core radius a-h, incident from +x.
    Solves for normalized outgoing amplitudes (divide each column by H_n).
    """
    p=-np.sin(np.deg2rad(t))
    q=k*np.cos(np.deg2rad(t))
    n=np.arange(-N,N+1)
    j=sp.jv(n,q*a)
    jp=q*sp.jvp(n,q*a)
    H=sp.hankel1(n,q*a)
    D=q*sp.h1vp(n,q*a)/H
    b1=np.zeros((len(n),2,2),complex)
    if bare:
        b1[:,0,0]=-j
        b1[:,1,1]=-jp/D
    else:
        r=a-h
        qm=k*np.sqrt(er*mr-p**2+0j)
        A=(q/qm)**2
        def adm(J,Y):
            return qm*(sp.jvp(n,qm*a)*Y-sp.yvp(n,qm*a)*J)/(sp.jv(n,qm*a)*Y-sp.yv(n,qm*a)*J)
        du=adm(sp.jv(n,qm*r),sp.yv(n,qm*r))
        dv=adm(sp.jvp(n,qm*r),sp.yvp(n,qm*r))
        B=np.zeros_like(b1)
        B[:,0,0]=A*er*du
        B[:,1,1]=A*mr*dv
        B[:,0,1]=(A-1)*p*1j*n/a
        B[:,1,0]=-B[:,0,1]
        if fault:
            B[:,0,1]=B[:,1,0]=0
        I=np.eye(2)
        b1=np.linalg.solve(D[:,None,None]*I-B,j[:,None,None]*B-jp[:,None,None]*I)
    return ((2*(-1.)**n/H) @ b1.reshape(-1,4)).reshape(2,2) @ np.diag([1,-1])

@lru_cache(maxsize=12)
def operators(q,N,Q):
    """Unit aperture. R maps air y derivative to value. D maps value to y derivative.
    Integrate the weak logarithm in physical space with t=s^4 and exact overlaps.
    """
    s,w=sp.roots_legendre(Q)
    s=.5*(1+s)
    t=s**4
    G=(-.5j)*sp.hankel1(0,q*t)*(2*s**3*w)
    n=np.pi*np.arange(N+1)
    S=np.sin(n[:,None]*t)
    T=S @ G
    U=np.cos(n[:,None]*t) @ (G*(1.-t))
    m=n[:,None]
    d=m*m-n*n
    np.fill_diagonal(d,1.)
    E=((np.arange(N+1)[:,None]+np.arange(N+1))%2==0)
    R=2*(n*T-m*T[:,None])/d*E
    Y=2*(m*T-n*T[:,None])/d*E
    Z=T[1:]/n[1:]
    np.fill_diagonal(R,np.r_[2*U[0],U[1:]+Z])
    np.fill_diagonal(Y,np.r_[0,U[1:]-Z])
    scale=np.r_[1,np.sqrt(2.)*np.ones(N)]
    R*=scale[:,None]*scale
    D=(m*n*R-2*q*q*Y)[1:,1:]
    return R,D

def project(x,N):
    """Integral of normalized sin/cos times exp(i*x*(s-.5)), s in [0,1]."""
    n=np.pi*np.arange(N+1)[:,None]
    plus=np.sinc((x+n)/(2*np.pi))*np.exp(1j*n/2)
    minus=np.sinc((x-n)/(2*np.pi))*np.exp(-1j*n/2)
    Pc=(plus+minus)/np.sqrt(2.)
    Pc[0]/=np.sqrt(2.)
    Ps=(plus-minus)[1:]/(1j*np.sqrt(2.))
    return Ps,Pc

def groove(k,t,er,mr,width,h=DEPTH,phi=PHI,N=80,Q=None,fault=False,return_traces=False):
    """Difference from plane for material-filled rectangular groove in infinite PEC.
    Centered aperture at y=0, external air at y>0. Lengths scaled to width.
    """
    p=-np.sin(np.deg2rad(t))
    q=k*width*np.cos(np.deg2rad(t))
    qm2=(k*width)**2*(er*mr-p*p)
    A=q*q/qm2
    c=(A-1)*p
    if fault:
        c=0.
    R,D=operators(float(q),N,Q or 3*N+80)
    n=np.pi*np.arange(N+1)
    alpha=np.sqrt(qm2-n*n+0j)
    tan=np.tan(alpha*(h/width))
    L=A*er*alpha[1:]/tan[1:]
    M=-A*mr*alpha*tan
    B=np.diag(c*n)[:,1:]
    ky=q*np.sin(np.deg2rad(phi))
    Ps,Pc=project(-q*np.cos(np.deg2rad(phi)),N)
    # Air: u_y=-2i*ky*Ps + D U, V=2Pc+R W. Matching: u_y=L U+B^T V, W=M V+B U.
    lhs=np.block([[D-np.diag(L), -B.T],[-R[:,1:]*(c*n[1:]),np.eye(N+1)-R*M]])
    rhs=np.zeros((2*N+1,2*len(phi)),complex)
    rhs[:N,::2]=2j*ky*Ps
    rhs[N:,1::2]=-2*Pc
    uv=solve(lhs,rhs,check_finite=False)
    U=uv[:N]
    V=uv[N:]
    W=M[:,None]*V
    W[1:]+=(c*n[1:])[:,None]*U
    if return_traces:
        return U,V,W,Ps,Pc,ky
    tm=np.einsum('ij,ijk,j->jk',Ps,U.reshape(N,-1,2),ky)
    te=np.einsum('ij,ijk->jk',Pc,W.reshape(N+1,-1,2))/1j
    return np.stack([tm,te],axis=1)
