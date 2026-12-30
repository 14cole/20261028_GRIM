"""Regular finite-panel reactions to groove aperture layers, positive time convention."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre,j1,y1,j0,y0,jv
from scipy.linalg import solve
from functools import lru_cache
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'oblique'))
from reference import operators
cases=json.loads((here.parent/'cases.json').read_text())
theta=np.arange(0,181,5)
look=np.array([np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))])
def grid(p,q,l,wave,center=None,radius=None,M=20):
    u,v=roots_legendre(q)
    groups=[]
    for z,d in zip(p[:-1],np.diff(p,axis=0)):
        L=np.linalg.norm(d)
        e=min(L/2,.24*wave)
        b=e*.25**np.arange(l-1,-1,-1)
        c=np.r_[0,b,np.linspace(e,L-e,max(1,1+int(np.ceil((L-2*e)/(.42*wave))))),L-b,L]
        if center is not None and z[1]==center[1] and d[1]==0:
            # Resolve the two poles of the ring-angle quadrature nearest the top.
            s=center[0]-z[0]
            b=np.linspace(-1.,1.,max(9,M//2+1))
            extra=np.r_[b,1+np.array([.15,.5,1.5]),-1-np.array([.15,.5,1.5])]
            c=np.r_[c,s+radius*extra]
        c=np.unique(c[(c>=0)&(c<=L)])
        c=c[np.r_[True,np.diff(c)>1.e-13*L]]
        x=((u+1)*np.diff(c)[:,None]/2+c[:-1,None]).ravel()
        wt=(v*np.diff(c)[:,None]/2).ravel()
        groups.append((z+x[:,None]*(d/L),wt,np.tile(np.array([-d[1],d[0]])/L,(len(x),1))))
    return tuple(np.concatenate(xs,axis=0) for xs in zip(*groups))
def kernel(x,n,w,k):
    # Multiplier matrix of the double layer including quadrature weights.
    d=x[:,None,:]-x
    r=np.hypot(d[:,:,0],d[:,:,1])
    np.fill_diagonal(r,1.)
    dot=np.einsum('ijk,jk->ij',d,n)
    C=dot/r*w
    lap=(C/r).sum(1)/(2*np.pi)
    z=k*r
    A=C*(-.25j*k)*(j1(z)-1j*y1(z))
    A[np.diag_indices_from(A)]-=lap+.5
    return A
def P(x,k):return np.exp(1j*k*(x@look))
def rectangles(W,H,mid,w,f,q,M,l,edge_fraction=.30):
    # Double and single layer densities for plane waves + point aperture sources.
    a=W/2;b=H/2
    wave=299.792458/f
    k=2*np.pi/wave
    origin=np.array([mid,b])
    radius=min(.23*wave,.36*H,edge_fraction*(a-abs(mid)))
    assert radius>2*w
    p=np.array([[a,b],[a,-b],[-a,-b],[-a,b],[a,b]])
    x,wt,n=grid(p,q,l,wave,origin,radius,M)
    K=kernel(x,n,wt,k)
    Pm=P(x,k)
    dP=1j*k*(n@look)*Pm
    # Lagrange interpolation in the transverse source coordinate.
    t,h=roots_legendre(q)
    lips=origin+np.c_[t*w/2,t*0]
    d=x[:,None,:]-lips
    z=np.hypot(d[:,:,0],d[:,:,1])*k
    z[x[:,1]==b]=1.
    D=(-.25j*k*k)*(j1(z)-1j*y1(z))/z
    D[x[:,1]==b]=0.
    # cancel 2D U and -2S W/w on the three non-top PEC faces
    rhs=np.hstack([-Pm,-2*w*D*d[:,:,1]])
    rhsv=np.hstack([-dP,-2*D*np.einsum('ijk,ik->ij',d,n)])
    # Use weighted densities. Multiply VV by the quadrature weights before solving.
    K[np.diag_indices_from(K)]+=.5
    den=wt[:,None]*solve(K,rhs,check_finite=False)
    K[np.diag_indices_from(K)]-=1
    denv=solve(K.T,rhsv*wt[:,None],check_finite=False)
    # Radiation on the semicircle from the regular fields excluding the aperture layer.
    phi=(np.arange(M)+.5)*np.pi/M
    ring=origin+radius*np.c_[np.cos(phi),np.sin(phi)]
    d=ring[:,None,:]-x
    z=k*np.hypot(d[:,:,0],d[:,:,1])
    hh=(-.25j*k*k*(j1(z)-1j*y1(z))/z*np.einsum('ijk,jk->ij',d,n))@den
    vv=(-.25j*(j0(z)-1j*y0(z)))@denv
    hh[:,:len(theta)]+=P(ring,k);vv[:,:len(theta)]+=P(ring,k)
    # Odd HH and even VV. Normalize by Jm(k r) on the sampling arc.
    m=np.arange(M//2)[:,None]
    j=jv(m,k*radius)
    vh=(2/M*np.cos(m*phi)@vv)/j
    vh[0]*=.5
    dh=(2/M*np.sin(m[1:]*phi)@hh)/j[1:]
    # On the top face use Jm(k x) and m Jm(k x)/x.
    # These Gauss rules are even except at q=11. Use the Bessel recurrence to get x=0.
    xi=k*t*w/2
    u=.5*k*w*(jv(m[1:]-1,xi)+jv(m[1:]+1,xi)).T@dh
    v=jv(m,xi).T@vh
    plain=-np.array([np.sum(dP*den[:,:len(theta)],axis=0),np.sum(Pm*denv[:,:len(theta)],axis=0)])
    return u,v,plain
def projection(N,q):
    # Integrate each cardinal polynomial over the aperture against sin/cos.
    t,h=roots_legendre(q)
    b=np.arange(q)
    n=np.pi*np.arange(1,N+1)[:,None]
    from scipy.special import eval_legendre,spherical_jn
    leg=((2*b[:,None]+1)*h/2)*eval_legendre(b[:,None],t)
    J=spherical_jn(b,n/2)*np.exp(1j*n/2)*(1j)**b
    L=np.sqrt(2)*J@leg
    return L.imag,np.vstack([.5*h,L.real])
def match(geom,f,N,q,uv,eps=None):
    W,H,mid,w,depth,er,ei,_=geom
    eps=er+1j*ei if eps is None else eps
    kw=2*np.pi*f/299.792458*w
    # R, D for exp(+iwt). R maps normal derivative times width to magnetic field.
    R,D=[x.conj() for x in operators(kw,N,3*N+80)]
    modes=np.pi*np.arange(N+1)
    alpha=np.sqrt(kw**2*eps-modes**2+0j)
    c=np.tan(alpha*(depth/w))
    L=alpha[1:]/c[1:]
    M=-alpha*c/eps
    hs,vc=projection(N,q)
    h,v=uv
    q0=hs@h[:,:len(theta)]
    u0=vc@v[:,:len(theta)]
    Ah=(hs@h[:,len(theta):])@hs.T
    Av=(vc@v[:,len(theta):])@vc.T
    U=solve(np.diag(L)-D-Ah,q0)
    Wn=solve(np.eye(N+1)-(R+Av)*M,u0)*M[:,None]
    return np.array([-np.sum(q0*U,axis=0),np.sum(u0*Wn,axis=0)])
levels={80:(8,16,7),160:(11,20,9),320:(13,26,11),640:(16,32,12)}
def calc(name,f,N,geom=None,edge_fraction=.30):
    geom=cases[name] if geom is None else geom
    q,M,l=levels[N]
    u,v,plain=rectangles(*geom[:4],f,q,M,l,edge_fraction)
    return np.array([match(geom,f,N,q,(u,v),eps) for eps in [None,1.]]+[plain])
def direct(name,f,q=11,l=9):
    W,H,mid,w,depth,*_=cases[name]
    a,b,c,d=W/2,H/2,mid-w/2,mid+w/2
    k=2*np.pi*f/299.792458
    result=[]
    for slot in [False,True]:
        p=np.array([(c,b)]+([(c,b-depth),(d,b-depth)] if slot else [])+[(d,b),(a,b),(a,-b),(-a,-b),(-a,b),(c,b)])
        x,wt,n=grid(p,q,l,2*np.pi/k)
        K=kernel(x,n,wt,k)
        u=P(x,k)
        v=1j*k*(n@look)*u
        K[np.diag_indices_from(K)]+=.5
        Hh=solve(K,-u,check_finite=False)
        K[np.diag_indices_from(K)]-=1
        Vv=solve(K.T,-wt[:,None]*v,check_finite=False)
        result.append(-np.array([np.sum(v*wt[:,None]*Hh,axis=0),np.sum(u*Vv,axis=0)]))
    return np.array(result)
def score(x,y):
    pct=np.max(abs(x-y),axis=1)/np.max(abs(y),axis=1)*100
    db=np.max(abs(20*np.log10(abs(x/y))),axis=1)
    rel=np.max(abs(x/y-1),axis=1)
    return np.stack([pct,db,rel],axis=1)
def run(name,f,N):
    out=calc(name,f,N)
    np.save(here/f'{name}_{f:g}_{N}.npy',out)
    print('saved',name,f,N,'peaks',np.max(abs(out),axis=2),flush=True)
if __name__=='__main__':
    run(sys.argv[1],float(sys.argv[2]),int(sys.argv[3]))
