"""Whole-conductor quadrilateral EFIE with exact cyclic block elimination.

Every basis on the artificial filled patch is constrained to zero. New
functions share a current on the physical fin root. No modal cutoff, open
ends or axial domain division. All ports use the original aft origin.
"""
from pathlib import Path
import time,sys,resource,ctypes as ct
import numpy as np
from scipy.fft import fft,ifft
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from mesh import make,strip,rotate
HERE=Path(__file__).resolve().parent
def library(path):
    global kernel
    kernel=ct.CDLL(str(Path(path).resolve()/'panels.so')).panels
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    kernel.argtypes=[P,I,P,P,I,P,I,I,D,I,I,I,P]
    kernel.restype=None

def matrix(x,i,y,j,k,rule):
    x,y=[np.ascontiguousarray(t,dtype=np.float64).reshape(-1,4,3) for t in (x,y)]
    i,j=[np.ascontiguousarray(t,dtype=np.int32).reshape(-1,4) for t in (i,j)]
    assert len(x)==len(i) and len(y)==len(j)
    out=np.zeros((np.max(abs(i)),np.max(abs(j))),complex)
    kernel(x.ctypes.data,len(x),i.ctypes.data,y.ctypes.data,len(y),j.ctypes.data,*out.shape,
           k,*rule,out.ctypes.data)
    return out

def looks(az,el):
    t,p=np.meshgrid(np.deg2rad(az),np.deg2rad(el),indexing='ij')
    t,p=t.flatten(),p.flatten()
    d=np.stack([np.cos(p)*np.cos(t),np.cos(p)*np.sin(t),np.sin(p)],1)
    h=np.stack([-np.sin(t),np.cos(t),t*0],1)
    v=np.cross(h,d)
    return d,np.stack([v,h],1).reshape(-1,3)

def drive(p,ix,d,e,k,g=4):
    """All RHS and the reciprocal far-field weights in the same normalization."""
    p=p.reshape(-1,4,3)
    ix=ix.reshape(-1,4)
    b=np.zeros((abs(ix).max(),len(e)),complex)
    z,w=np.polynomial.legendre.leggauss(g)
    for start in range(0,len(p),640):
        a,x,y,r=p[start:start+640].transpose(1,0,2)
        q=y-x-r+a
        x=x-a;r=r-a
        val=np.zeros((len(a),4,len(e)),complex)
        for i,u in enumerate((z+1)/2):
            for j,v in enumerate((z+1)/2):
                f=x+v*q
                l=r+u*q
                pos=a+u*f+v*r
                wave=np.exp(1j*k*(pos@d.T))*(w[i]*w[j]/4)
                f=(f@e.T)*np.repeat(wave,2,axis=1)
                l=(l@e.T)*np.repeat(wave,2,axis=1)
                val[:,0]+=(u-1)*f;val[:,1]+=u*f
                val[:,2]+=(v-1)*l;val[:,3]+=v*l
        ident=ix[start:start+len(a)]
        for side in range(4):
            for sign in (1,-1):
                x=sign*ident[:,side]
                take=x>0
                key=x[take]-1
                # There is at most one of each sign on the whole shape,
                # including the neighboring panels in each arm.
                assert np.unique(key).size==len(key)
                b[key]+=sign*val[take,side]
    return b

def relative(x,y):
    return np.linalg.norm(x-y)/np.linalg.norm(y)

def solve(z,b,report):
    n=np.linalg.norm(z,ord=1)
    fac=lu_factor(np.asfortranarray(z),overwrite_a=True,check_finite=False)
    x=lu_solve(fac,b,check_finite=False)
    rc,info=zgecon(fac[0],n)
    assert not info and rc>0
    report.append([1/rc,relative(z@x,b)])
    return x

def full(shell,ix,arm,ie,touched,k,rule,d,e,g=4):
    """Reference audit only, directly assemble all physical panels."""
    M,L=shell.shape[:2]
    assert M%4==0
    h=2*L-1
    killed=np.concatenate([touched+j*M*h//4 for j in range(4)])
    keep=np.setdiff1d(np.arange(M*h),killed)
    relabel=np.zeros(M*h+1,int)
    relabel[keep+1]=np.arange(len(keep))+1
    assert np.sum(relabel>0)==M*h-len(killed)
    original=relabel[abs(ix)]*np.sign(ix)
    X=np.concatenate([shell.reshape(-1,4,3)]+[rotate(arm,j) for j in range(4)])
    I=np.concatenate([original.reshape(-1,4)]+[ie+np.sign(ie)*(len(keep)+j*abs(ie).max()) for j in range(4)])
    assert (np.bincount(abs(I).flatten())[1:]==2).all()
    assert (np.bincount(abs(I).flatten(),weights=np.sign(I).flatten())==0).all()
    A=matrix(X,I,X,I,k,rule)
    b=drive(X,I,d,e,k,g)
    return -np.sum(b*solve(A,b,[]),axis=0)/(4*np.pi)

def rss():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
def run(shell,ix,k,rule,d,e,extra=None,g=4):
    cpu=time.process_time()
    wr=time.perf_counter()
    steps=[]
    def log(label):
        steps.append([time.process_time()-cpu,time.perf_counter()-wr,rss()])
        print(label,np.round(steps[-1],3),flush=True)
    M,L=shell.shape[:2]
    h=2*L-1
    assert ix.max()==M*h
    # One azimuth cell supplies both incident pieces of its left edge,
    # after shifting the right row's source cell by one.
    A=matrix(shell[0],ix[0],shell,ix,k,rule).reshape(h+L,M,h)
    A[:L]+=np.roll(A[h:],-1,axis=1)
    A=fft(A[:h],axis=1,overwrite_x=True)
    log('wall matrix')
    b=fft(drive(shell,ix,d,e,k,g).reshape(M,h,-1),axis=0,overwrite_x=True)
    log('wall drive')
    if extra is not None:
        arm,ie,touched=extra
        K=abs(ie).max()
        n=K+len(touched)
        B=fft(matrix(arm,ie,shell,ix,k,rule).reshape(K,M,h),axis=1,overwrite_x=True)
        S=np.zeros((4,n,n),complex)
        a=np.zeros((4,n,len(e)),complex)
        for j in range(4):
            S[j,:K,:K]=matrix(arm,ie,rotate(arm,j),ie,k,rule)
            a[j,:K]=drive(rotate(arm,j),ie,d,e,k,g)
        a=fft(a,axis=0,overwrite_x=True)
        S=ifft(S,axis=0,overwrite_x=True)*4
        log('arm and cross matrices')
        def cross(m):
            T=np.zeros((h,n),complex)
            T[:,:K]=B[:,m].T
            T[touched%h,K+np.arange(len(touched))]=np.exp(-2j*np.pi*m*(touched//h)/M)/k
            return T
    bare=np.zeros(len(e),complex)
    diag=[]
    symmetry=[]
    for m in range(M):
        block=A[:,(-m)%M]
        symmetry.append(relative(block,A[:,m].T))
        if extra is None:
            x=solve(block,b[m],diag)
        else:
            # No interpolated tails. Each shell harmonic contributes to
            # one of the four independent arm sectors.
            r=m%4
            D=cross(m)
            G=cross(-m).T
            x=solve(block,np.concatenate([b[m],D],1),diag)
            a[r]-=(4/M)*G@x[:,:len(e)]
            S[r]-=(4/M)*G@x[:,len(e):]
        bare+=np.einsum('ij,ij->j',b[-m],x[:,:len(e)])/M
    log('body elimination')
    field=bare.copy()
    sector=[]
    if extra is not None:
        for j in range(4):
            symmetry.append(relative(S[j],S[-j].T))
            y=solve(S[j],a[j],diag)
            v=np.einsum('ij,ij->j',a[-j],y)/4
            sector.append(-v/(4*np.pi))
            field+=v
    log('complete')
    return dict(amp=-field/(4*np.pi),bare=-bare/(4*np.pi),sector=np.array(sector),
                diag=np.array(diag),symmetry=np.array(symmetry),rule=rule,drive_order=g,stages=np.array(steps),
                cpu_s=steps[-1][0],wall_s=steps[-1][1],peak_MiB=rss())

def calc(n,M,f,case,rule,radial=0):
    shell,ix,arm,ie,touched,meta=make(n,M,case=='swept',radial=radial)
    print(meta,flush=True)
    az=np.arange(0,90,5);el=np.array([-60,0,60])
    d,e=looks(az,el)
    v=run(shell,ix,2*np.pi*f/.299792458,rule,d,e,(arm,ie,touched))
    for label in ['amp','bare']:
        v[label]=np.tile(v[label].reshape(18,3,2),(4,1,1))
    print('checks',v['diag'].max(0),max(v['symmetry']),flush=True)
    assert np.all(np.isfinite(v['amp'])) and max(v['diag'][:,1])<1e-7 and max(v['symmetry'])<1e-7
    return dict(v,**meta,az=np.arange(0,360,5),el=el,GHz=f,case=case)

if __name__=='__main__':
    library(sys.argv[1])
    tag,case=sys.argv[2:4]
    n,M,f,far,near,sing,*opts=map(int,sys.argv[4:])
    a=calc(n,M,f,case,(far,near,sing),*opts)
    np.savez_compressed(HERE/f'{case}_{f}_{tag}.npz',**a)
