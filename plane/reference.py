"""Independent scalar Lippmann-Schwinger collocation. All lengths in meters.
exp(+iwt). Use the electric field in TM (mu=1), magnetic in TE (eps=1).
"""
import numpy as np
from scipy.special import hankel2
from scipy.spatial.distance import cdist
from scipy.linalg import solve
from scipy.fft import fft2, ifft2
C=299792458.
Z=376.730313668
def wave(k,xy,a):
    phi=np.deg2rad(a)
    return np.exp(1j*k*(xy@np.array([np.cos(phi),np.sin(phi)])))

def anti(x,y):
    # integral of log r on rectangle from origin
    return x*y*(.5*np.log(np.maximum(x*x+y*y,1.e-200))-1.5)+.5*(
        x*x*np.arctan(y/np.where(x==0,1,x))+y*y*np.arctan(x/np.where(y==0,1,y)))
def green(k,x,y,dx,dy):
    r=np.hypot(x,y)
    safe=np.where(r>0,r,1)
    g=-.25j*hankel2(0,k*safe)
    # remove the log, interpolate regular part by center value
    smooth=np.where(r==0,-.25j-(np.log(k/2)+np.euler_gamma)/(2*np.pi),g+np.log(safe)/(2*np.pi))
    if dy:
        avg=sum(s*t*anti(x+s*dx/2,y+t*dy/2) for s in [-1,1] for t in [-1,1])/(dx*dy)
    else:
        def F(z):
            return z*(.5*np.log(np.maximum(z*z+y*y,1.e-200))-1)+y*np.arctan(z/np.where(y==0,1,y))
        avg=(F(x+dx/2)-F(x-dx/2))/dx
    return smooth-avg/(2*np.pi)
def grid(w,h,n,m):
    dx=w/n;dy=h/m
    xy=np.stack(np.meshgrid((np.arange(n)+.5)*dx-w/2,(np.arange(m)+.5)*dy-h/2),axis=-1)
    return xy.reshape(-1,2),dx,dy
def body(f,w,h,eps,a,n,m,fin=0,R=377,gap=0,ns=0,disk=False):
    k=2*np.pi*f*1e9/C
    xy,dx,dy=grid(w,h,n,m)
    if disk: xy=xy[(xy**2).sum(axis=1)<(w/2)**2]
    nv=len(xy)
    weights=np.full(nv,k*k*(eps-1)*dx*dy,complex)
    if fin:
        sheet,ds,_=grid(fin,0,ns,1)
        sheet[:,0]+=(w+fin)/2+gap
        xy=np.vstack([xy,sheet])
        weights=np.r_[weights,np.full(ns,-1j*k*Z/R*ds)]
    b=wave(k,xy,a)
    M=np.eye(len(xy),dtype=complex)
    for l,u,d,e in [(0,nv,dx,dy),(nv,len(xy),ds if fin else 0,0)]:
        if u==l: continue
        for i in range(0,len(xy),128):
            x,y=(xy[i:i+128,None,:]-xy[None,l:u,:]).transpose(2,0,1)
            M[i:i+128,l:u]-=green(k,x,y,d,e)*weights[None,l:u]
    return np.sum(b*weights[:,None]*solve(M,b),axis=0)

def slab(f,w,h,eps,a,n,m):
    # solve by Neumann series for weakly loaded slabs
    k=2*np.pi*f*1e9/C
    xy,dx,dy=grid(w,h,n,m)
    wgt=k*k*(eps-1)*dx*dy
    X,Y=np.meshgrid(np.arange(2*n),np.arange(2*m))
    G=wgt*green(k,np.minimum(X,2*n-X)*dx,np.minimum(Y,2*m-Y)*dy,dx,dy)
    norm=np.sum(abs(G))
    if norm>=.99: raise ValueError(norm)
    H=fft2(G)
    b=wave(k,xy,a).T.reshape(-1,m,n)
    total=b.copy()
    for i in range(100):
        inc=ifft2(fft2(total,s=G.shape)*H)[:,:m,:n]+b
        if np.max(abs(inc-total))<1e-11*(1-norm): break
        total=inc
    else: raise ValueError('unconverged iteration')
    return wgt*np.sum(inc*b,axis=(1,2))

def pec(f,w,a,n):
    # x=L cos(t), unknown source charge per dt. Product integrate J0 log|cos t - cos u|
    # by exact cosine moments; midpoint on smooth remainder.
    from scipy.special import j0
    k=2*np.pi*f*1e9/C
    t=(np.arange(n)+.5)*np.pi/n
    x=w/2*np.cos(t)
    j=np.arange(1,n)
    B=np.cos(t[:,None]*j)
    Log=(-np.log(2)-2*(B/j)@B.T)*np.pi/n
    d=np.abs(x[:,None]-x[None,:])
    r=np.where(d==0,1,d)
    regular=np.where(d==0,-.25j-(np.log(k*w/4)+np.euler_gamma)/(2*np.pi),
        -.25j*hankel2(0,k*r)+j0(k*r)*np.log(2*r/w)/(2*np.pi))
    M=regular*np.pi/n-j0(k*d)*Log/(2*np.pi)
    b=wave(k,np.c_[x,x*0],a)
    return -np.pi/n*np.sum(b*solve(M,b),axis=0)

if __name__=='__main__':
    from scipy.special import jv,jvp,h2vp
    f=3; w=.02; eps=4; k=2*np.pi*f*1e9/C
    x=k*w/2;y=x*np.sqrt(eps)
    for p in [8,16]:
        j=np.arange(-p,p+1)
        D=np.sqrt(eps)*jvp(j,y)/jv(j,y)
        exact=4j*np.sum((-1.)**j*(D*jv(j,x)-jvp(j,x))/(h2vp(j,x)-D*hankel2(j,x)))
        print('Mie disk',p,exact)
    for n in [12,24,40,56]:
        v=body(f,w,w,eps,[0],n,n,disk=True)[0]
        print('volume disk',n,v,abs(v/exact-1))
    for n in [32,64,128]:
        z=pec(f,1.e-7,[0],n)[0]
        print('PEC small strip ratio to static log capacity',n,-z*(-.25j-(np.log(k*1.e-7/8)+np.euler_gamma)/(2*np.pi)))
        print('PEC resonant size strip',pec(f,.15,[0,45,90],n))
    print('FFT vs direct',slab(f,.065,.0006,4,[0,90],128,4)-body(f,.065,.0006,4,[0,90],128,4))
