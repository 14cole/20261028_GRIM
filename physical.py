"""Continuous-boundary validation of the skew two-interface control at 3 GHz.

Equivalent line sources enforce continuity of trace and beta-weighted flux.
Source geometry and convention follow Claude's G2D-0041 method. This version
offsets the source grid and tests a separate grid of boundary conditions.
"""
import json,sys,time,resource,hashlib
from pathlib import Path
import numpy as np
from scipy import special,linalg
root=Path(__file__).resolve().parent
k0=2*np.pi*3e9/299792458.
eps=np.array([1,3.07-.063j,9-.2j])
k=k0*np.sqrt(eps)
theta=np.deg2rad(np.arange(361.))
directions=np.exp(1j*theta)
rotation,phase=np.random.default_rng(39013).uniform(-np.pi,np.pi,2)

def dot(z,w):
    return z.real[:,None]*w.real+z.imag[:,None]*w.imag

def curve(inner,t):
    if inner:
        a,b,m,amp,phi,c=.049,.028,4,.12,.71+phase,.019-.012j
    else:
        a,b,m,amp,phi,c=.137,.098,5,.053,0.,0.
    radius=1.+amp*(np.cos(m*t+phase)+.38*np.sin(3*t-.6))
    rate=amp*(1.14*np.cos(3*t-.6)-m*np.sin(m*t+phase))
    base=a*np.cos(t)+1j*b*np.sin(t)
    tang=-a*np.sin(t)+1j*b*np.cos(t)
    z=(base*radius*np.exp(1j*phi)+c)*np.exp(1j*rotation)
    derivative=(base*rate+tang*radius)*np.exp(1j*(rotation+phi))
    return z,-1j*derivative/np.abs(derivative)

def matrices(src,counts,shift):
    dims=tuple(2*n for n in counts)
    nc=sum(len(z) for z in src)
    B=np.zeros((sum(dims),len(theta)),complex)
    A=np.zeros((sum(dims),nc),complex)
    starts=np.cumsum([0]+[len(z) for z in src])
    for side,n in enumerate(counts):
        t=2*np.pi*(np.arange(n)+shift)/n
        z,normal=curve(side,t)
        j=sum(dims[:side])
        if side==0:
            B[:n]=-np.exp(1j*k0*dot(z,directions))
            B[n:2*n]=1j*dot(normal,directions)*B[:n]
        for s in range(side,side+3):
            region=(0,1,1,2)[s]
            sign=1 if region==side else -1
            delta=z[:,None]-src[s]
            r=abs(delta)
            col=slice(starts[s],starts[s+1])
            A[j:j+n,col]=sign*special.hankel2(0,k[region]*r)
            nr=(delta*normal[:,None].conj()).real/r
            A[j+n:j+2*n,col]=-sign*k[region]/k0*special.hankel2(1,k[region]*r)*nr
    return A,B,starts

def weight(a,counts,starts,beta):
    mat=a.copy()
    for side,n in enumerate(counts):
        j=2*sum(counts[:side])+n
        for part in range(side,side+3):
            mat[j:j+n,starts[part]:starts[part+1]]/=beta[(0,1,1,2)[part]]
    return mat

def solve(p,q,stagger,scale):
    source=[]
    for side,n in enumerate([p,q]):
        t=2*np.pi*(np.arange(n)+stagger)/n
        for sign in [1,-1]:
            source.append(curve(side,t+sign*2j*np.pi*scale/n)[0])
    counts=[int(2.5*p),int(2.5*q)]
    hold=[p+13,q+19]
    a,b,starts=matrices(source,counts,0.)
    z,c,_=matrices(source,hold,.37)
    result,detail=[],[]
    for label,beta in [('VV',eps),('HH',np.ones(3))]:
        mat=weight(a,counts,starts,beta)
        size=linalg.norm(mat,axis=0)
        mat/=size
        y,_,rank,sv=linalg.lstsq(mat,b,cond=1.e-14,lapack_driver='gelsd')
        x=y/size[:,None]
        field=-4j*np.sum(x[:p]*np.exp(1j*k0*dot(source[0],directions)),axis=0)
        err=np.max(linalg.norm(mat@y-b,axis=0)/linalg.norm(b,axis=0))
        trial=weight(z,hold,starts,beta)
        off=np.max(linalg.norm(trial@x-c,axis=0)/linalg.norm(c,axis=0))
        assert np.isfinite(field).all() and np.isfinite(off) and np.isfinite(err)
        detail.append(dict(pol=label,rank=int(rank),n=len(x),train=float(err),held=float(off),
                           peak_source=float(abs(x).max())))
        result.append(field)
        del mat,trial
    return np.column_stack(result),detail

if __name__=='__main__':
    i=int(sys.argv[1])
    settings=[(320,384,.5,4.5),(400,500,.21,5.)][i]
    start=time.perf_counter()
    field,checks=solve(*settings)
    dest=root/'local'/('source'+str(i))
    dest.mkdir()
    np.save(dest/'fields.npy',field,allow_pickle=False)
    report=dict(settings=settings,checks=checks,seconds=time.perf_counter()-start,
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        fields=hashlib.sha256(field.tobytes()).hexdigest())
    print(report,flush=True)
    (dest/'stats.json').write_text(json.dumps(report,allow_nan=False)+'\n')
