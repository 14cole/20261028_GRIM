"""Periodic logarithmic product integration for the exterior 2D scalar Dirichlet problem."""
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.special import hankel2,j0,j1

def smooth(t,kind):
    if kind=='circle':
        r=np.full_like(t,.055); dr=np.zeros_like(t); ddr=np.zeros_like(t)
        xy=(1.,1.); shift=(0.,0.)
    else:
        modes=[(.13,2,.24),(.11,3,1.41),(.035,5,.7)]
        r=.057*(1+sum(c*np.sin(q*t+p) for c,q,p in modes))
        dr=.057*sum(c*q*np.cos(q*t+p) for c,q,p in modes)
        ddr=-.057*sum(c*q*q*np.sin(q*t+p) for c,q,p in modes)
        xy=(1.25,.8); shift=(.004,-.006)
    d=np.column_stack((np.cos(t),np.sin(t)))
    d1=d[:,::-1].copy();d1[:,0]*=-1
    p=d*r[:,None]
    p1=d*dr[:,None]+d1*r[:,None];p2=d*(ddr-r)[:,None]+2*d1*dr[:,None]
    return p*xy+shift,p1*xy,p2*xy

def contour(t,kind,polygon_sides):
    if not polygon_sides:
        return smooth(t,kind)
    m=polygon_sides
    original=smooth(2*np.pi*np.arange(m)/m,kind)[0]
    i=np.floor(t*m/(2*np.pi)).astype(int)%m
    delta=original[(i+1)%m]-original[i]
    return original[i]+(t*m/(2*np.pi)-i)[:,None]*delta, delta*(m/(2*np.pi)), np.zeros_like(delta)

def operators(n, k, shape, polygon_sides=0, combined=True):
    if n%2 or (polygon_sides and n%polygon_sides):raise ValueError("Use an even node count divisible by the number of input polygon sides.")
    t=(np.arange(n)+.5)*2*np.pi/n
    z,zp,zpp=contour(t,shape,polygon_sides)
    v=np.linalg.norm(zp,axis=1)
    normals=np.column_stack((zp[:,1],-zp[:,0]))/v[:,None]
    h=2*np.pi/n
    # Periodic convolution eigenvalues of log(4 sin^2(t/2)).
    modes=np.abs(np.fft.fftfreq(n)*n)
    eig=np.zeros(n);eig[1:]=-2*np.pi/modes[1:]
    weights=np.fft.ifft(eig).real
    index=(np.arange(n)[:,None]-np.arange(n))%n
    lp=np.zeros(n);lp[1:]=np.log(4*np.sin(np.pi*np.arange(1,n)/n)**2)
    dx=z[:,None,0]-z[:,0];dy=z[:,None,1]-z[:,1]
    dist=np.hypot(dx,dy);np.fill_diagonal(dist,1.)
    u=k*dist
    s0=-.25j*hankel2(0,u);slog=-j0(u)/(4*np.pi)
    sreg=s0-slog*lp[index]
    np.fill_diagonal(slog,-1/(4*np.pi))
    np.fill_diagonal(sreg,-(np.log(k*v/2)+np.euler_gamma)/(2*np.pi)-.25j)
    S=(slog*weights[index]+sreg*h)*v[None,:]
    if not combined:return S,z,v,normals
    dot=(dx*normals[:,0]+dy*normals[:,1])/dist
    d0=-.25j*k*hankel2(1,u)*dot
    dlog=-k*j1(u)*dot/(4*np.pi)
    dreg=d0-dlog*lp[index]
    np.fill_diagonal(dlog,0.)
    np.fill_diagonal(dreg,np.sum(zpp*normals,axis=1)/(4*np.pi*v*v))
    D=(dlog*weights[index]+dreg*h)*v[None,:]
    A=D+1j*k*S
    A.ravel()[::n+1]+=.5
    return A,z,v,normals

def field(A,z,v,normals,k,angles,combined=True):
    h=2*np.pi/len(z)
    d=np.vstack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
    inc=np.exp(1j*k*(z@d))
    piv=lu_factor(A)
    phi=lu_solve(piv,-inc)
    factor=(1j*k*(normals@d+1)) if combined else 1
    # Bare pre-width amplitude B = -4i f in production's exp(+i omega t) convention.
    bare=-h*np.sum(v[:,None]*inc*factor*phi,axis=0)
    relative=np.linalg.norm(A@phi+inc,axis=0)/np.linalg.norm(inc,axis=0)
    return bare, float(np.max(relative))
