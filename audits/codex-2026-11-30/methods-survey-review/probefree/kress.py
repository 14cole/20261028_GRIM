"""Periodic product Nyström combined layers; time dependence exp(+i omega t)."""
from dataclasses import dataclass
import numpy as np
from scipy.fft import fft, ifft
from scipy.linalg import circulant, lu_factor, lu_solve
from scipy.linalg.lapack import zgecon
from scipy.special import hankel2, jv


@dataclass
class Curve:
    xy: np.ndarray
    normal: np.ndarray
    speed: np.ndarray
    curvature: np.ndarray


def circle(n, radius, center):
    t = 2 * np.pi * (np.arange(n) + .5) / n
    normal = np.column_stack((np.cos(t), np.sin(t)))
    return Curve(center + radius*normal, normal, np.full(n,radius), np.full(n,1./radius))


def rectangle(n, w, h, center, grade):
    v = .5*np.array([[-w,-h],[w,-h],[w,h],[-w,h]]) + center
    return polygon(v, n, grade)


def polygon(v, n, grade):
    if n % len(v):
        raise ValueError("supply equal numbers of nodes per side")
    m = n // len(v)
    q = (np.arange(m) + .5) / m
    # Rational sigmoid grading on each original side, preserving straight edges.
    a, b = q**grade, (1-q)**grade
    u = a/(a+b)
    du = grade*(q*(1-q))**(grade-1)/(a+b)**2 * len(v)/(2*np.pi)
    vector = np.roll(v,-1,axis=0) - v
    size = np.linalg.norm(vector,axis=1)
    normals = np.column_stack((vector[:,1], -vector[:,0]))/size[:,None]
    xy = (v[:,None,:]+vector[:,None,:]*u[None,:,None]).reshape(-1,2)
    return Curve(xy, np.repeat(normals,m,axis=0), (size[:,None]*du).ravel(), np.zeros(n))


def operators(src, dst, k, laplace=False):
    n = len(src.xy)
    h = 2*np.pi/n
    dx = dst.xy[:,None,0] - src.xy[None,:,0]
    dy = dst.xy[:,None,1] - src.xy[None,:,1]
    r = np.hypot(dx,dy)
    own = src is dst
    if own:
        np.fill_diagonal(r,1.)
    dots = dx*src.normal[:,0]+dy*src.normal[:,1]
    dott = dx*dst.normal[:,0,None]+dy*dst.normal[:,1,None]
    normals = dst.normal@src.normal.T
    green = -.25j*hankel2(0,k*r)
    prime = .25j*k*hankel2(1,k*r)
    double = -prime*dots/r
    adjoint = prime*dott/r
    local_h = h*src.speed[None,:]
    if not own:
        # H equals minus the Hessian in the r variable contracted with normals.
        second = -prime/r-k*k*green
        hyp = -(second-prime/r)*dots*dott/r**2-prime/r*normals
        return green*local_h, double*local_h, adjoint*local_h, hyp*local_h

    d = np.arange(n)
    m = np.fft.fftfreq(n, d=1./n)
    log_fourier = np.zeros(n)
    nz=m!=0
    log_fourier[nz]=-1/abs(m[nz])
    log_weights = circulant(2*np.pi*ifft(log_fourier).real)
    delta = np.abs(np.subtract.outer(d,d))
    chord = 2*np.sin(np.pi*delta/n)
    np.fill_diagonal(chord,1.)
    log = 2*np.log(chord)
    diagonal = np.diag_indices(n)
    green[diagonal]=-(np.log(k*src.speed/2)+np.euler_gamma)/(2*np.pi)-.25j
    double[diagonal]=-src.curvature/(4*np.pi)
    adjoint[diagonal]=-src.curvature/(4*np.pi)
    ls=-jv(0,k*r)/(4*np.pi)
    ls[diagonal]=-1/(4*np.pi)
    coeff=k*jv(1,k*r)/(4*np.pi*r)
    ld=-dots*coeff
    la=dott*coeff
    correction=log_weights-h*log
    def integrate(regular, singular):
        return (h*regular+correction*singular)*src.speed[None,:]
    s=integrate(green,ls)
    dlayer=integrate(double,ld)
    kp=integrate(adjoint,la)
    if laplace:
        # D0 applied to unit density on a closed CCW boundary is exactly -1/2.
        # Add the missing constant-density near weight and enforce the weighted adjoint.
        static=dots/(2*np.pi*r*r)
        static[diagonal]=-src.curvature/(4*np.pi)
        missing=-.5-np.sum(static*local_h,axis=1)
        dlayer[diagonal]+=missing
        kp[diagonal]+=missing
    # Maue moves both singular derivatives to tangential Fourier differentiation.
    # Retain one Nyquist representative so the composed symbol on even grids is -m².
    # An even grid with its Nyquist derivative set to zero yields a spurious mode here.
    ds = circulant(ifft(1j*m))/src.speed[:,None]
    hyp=k*k*s*normals+ds@s@ds
    return s,dlayer,kp,hyp


def potential(src, dst, k, orientation, eta, side, laplace=False):
    s,d,kp,h = operators(src,dst,k,laplace)
    if side:
        index=np.diag_indices_from(d)
        d[index] += .5*side
        kp[index] -= .5*side
    return orientation*d+1j*eta*k*s, orientation*h+1j*eta*k*kp


def cardinal(m,n):
    a=(np.arange(m)+.5)[:,None]/m-(np.arange(n)+.5)[None,:]/n
    interpolation=np.sinc(n*a)/np.sinc(a)
    return interpolation if n%2 else interpolation*np.exp(-1j*np.pi*a)


def self_potential(curve, fine, k, orientation, eta, side, laplace):
    if fine is None:
        return potential(curve,curve,k,orientation,eta,side,laplace)
    m,n=len(fine.xy),len(curve.xy)
    q=m//n
    if q*n!=m or q%2!=1:raise ValueError("Self integration needs an odd subdivision factor")
    select=np.arange(n)*q+q//2
    np.testing.assert_allclose(fine.xy[select],curve.xy,atol=2e-14)
    interp=cardinal(m,n)
    v,vn=potential(fine,fine,k,orientation,eta,side,laplace)
    return v[select]@interp,vn[select]@interp


def cross_potential(src, fine, dst, k, orientation):
    if fine is None:
        return potential(src,dst,k,orientation,-1,0)
    m,n=len(fine.xy),len(src.xy)
    interpolation=cardinal(m,n)
    field=np.empty((len(dst.xy),n),complex)
    normal=np.empty_like(field)
    for first in range(0,len(dst.xy),16):
        sl=slice(first,first+16)
        targets=Curve(dst.xy[sl],dst.normal[sl],dst.speed[sl],dst.curvature[sl])
        v,vn=potential(fine,targets,k,orientation,-1,0)
        field[sl]=v@interpolation
        normal[sl]=vn@interpolation
    return field,normal


def solve(outer, core, freq_hz, eps, mu, angles, fine_outer=None, fine_core=None, own_outer=None, own_core=None, laplace=False):
    k=2*np.pi*freq_hz/299792458.
    ks=k*np.sqrt(complex(eps)*mu)
    x,xn=self_potential(outer,own_outer,k,1,1,1,laplace)
    y,yn=self_potential(outer,own_outer,ks,1,-1,-1,laplace)
    z,zn=cross_potential(core,fine_core,outer,ks,-1)
    yc,ycn=cross_potential(outer,fine_outer,core,ks,1)
    zc,zcn=self_potential(core,own_core,ks,-1,-1,1,laplace)
    d=np.vstack((np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))))
    phase=np.exp(1j*k*(outer.xy@d))
    co=outer.normal@d
    zero=np.zeros((len(core.xy),len(outer.xy)))
    rhs=np.vstack((-phase,-1j*co*phase,np.zeros((len(core.xy),len(angles)))))
    far=(-1j*k)*(co+1)*phase*(2*np.pi/len(outer.xy)*outer.speed[:,None])
    out={}; info={}
    for pol,beta in [('TE',eps),('TM',mu)]:
        inner=(ycn/k,zcn/k) if pol=='TE' else (yc,zc)
        mat=np.block([[x,-y,-z],[xn/k,-yn/(k*beta),-zn/(k*beta)],[zero,*inner]])
        fac=lu_factor(mat)
        sol=lu_solve(fac,rhs)
        out[pol]=np.sum(far*sol[:len(outer.xy)],axis=0)
        rc,i=zgecon(fac[0],np.linalg.norm(mat,1))
        assert i==0
        info[pol]={'unknowns':len(mat),'cond1':float(1/rc),
                   'residual':float(np.max(np.linalg.norm(mat@sol-rhs,axis=0)/np.linalg.norm(rhs,axis=0)))}
    return out,info
