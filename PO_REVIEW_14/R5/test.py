"""Test interior electric constraints on exactly the Q346 Galerkin mesh."""
import ctypes as ct
import time,resource,sys
import numpy as np
from scipy.fft import fft,ifft
from scipy.linalg import lu_factor,lu_solve,svd,qr,solve_triangular
from build import Path,HERE,ROOT,geometry,whole
WEIGHTS=np.array([0.,.1,1.,10.,1.])
NPTS=np.array([0,24,24,24,8])
def probes():
    # Fixed locations independent of the solution. In each angular cell the
    # receiver lies on its bisector. The last 31 rings are never in the fit.
    p=[]
    for count,frac,shift in [(8,.59,.5),(16,.78,.37),(31,.47,.21)]:
        u=(np.arange(count)+shift)/count
        z=.022+u*2.31
        r=.1016;rho=(.6096**2+r*r)/(2*r)
        rw=np.where(z<.254,r*(2+z/.254)/3,r)
        nose=z>1.8288
        rw[nose]=r+np.sqrt(rho*rho-(z[nose]-1.8288)**2)-rho
        p.extend(zip(frac*rw,z))
    a=np.deg2rad(12.)
    return np.array([[r*np.cos(a),r*np.sin(a),z] for r,z in p])

def operator(out,p,ix,k,loc,g,dyadic):
    ptr,I,D=ct.c_void_p,ct.c_int,ct.c_double
    fn=ct.CDLL(str((out/'inside.so').resolve())).interior
    fn.argtypes=[ptr,ptr,I,I,D,ptr,I,I,I,ptr]
    fn.restype=None
    M,L=p.shape[:2]
    h=2*L-1
    P=np.ascontiguousarray(p);idx=np.ascontiguousarray(ix)
    A=np.empty((M//2+1,3*len(loc),h),complex)
    for i in range(0,len(loc),5):
        t=np.ascontiguousarray(loc[i:i+5])
        b=np.zeros((len(t)*3,M,h),complex)
        fn(P.ctypes.data,idx.ctypes.data,M*L,h*M,k,t.ctypes.data,len(t),g,dyadic,b.ctypes.data)
        tmp=ifft(b,axis=1,overwrite_x=True)
        A[:,3*i:3*(i+len(t))]=tmp.transpose(1,0,2)[:M//2+1]*M
    return A

def drives(p,ix,k,loc):
    M,L=p.shape[:2]
    d,e=whole.looks(np.array([0,5,10]),np.array([-60,0,60]))
    b=fft(whole.drive(p,ix,d,e,k,4).reshape(M,2*L-1,-1),axis=0,overwrite_x=True)
    v=[]
    for phi in np.arange(M)*2*np.pi/M:
        c,s=np.cos(phi),np.sin(phi)
        rot=np.array([[c,s,0],[-s,c,0],[0,0,1]])
        phase=np.repeat(np.exp(1j*k*(loc@rot@d.T)),2,axis=1)
        v.append(phase[:,None,:]*(rot@e.T)[None,:,:])
    g=fft(np.array(v).reshape(M,-1,len(e)),axis=0)
    w=np.linalg.norm((p[0,:,1]+p[0,:,2]-p[0,:,0]-p[0,:,3])/2,axis=-1)
    l=np.linalg.norm((p[0,:,2]+p[0,:,3]-p[0,:,0]-p[0,:,1])/2,axis=-1)
    return b,g,np.r_[w,(l[:-1]+l[1:])/2]

def ratio(a,b):return np.linalg.norm(a)/np.linalg.norm(b)

def fit(Z,b,A,g,scale,m):
    # y is the change to the surface drive in electric field units.
    # Minimize ||y||² + lambda² ||A x - g||², x=Z^-1(b+diag(scale)y).
    LU=lu_factor(np.asfortranarray(Z),overwrite_a=True,check_finite=False)
    x0=lu_solve(LU,b)
    Y=lu_solve(LU,A[:72].T,trans=1).T*scale[None,:]
    xs=[x0];sing=[];audit=np.nan
    for count,weights in [(72,WEIGHTS[1:4]),(24,WEIGHTS[4:])]:
        U,S,Vh=svd(Y[:count],full_matrices=False,check_finite=False)
        sing.append(S[0])
        u=U.conj().T@(g[:count]-A[:count]@x0)
        for weight in weights:
            y=Vh.conj().T@((S/(S*S+1/weight**2))[:,None]*u)
            x=x0+lu_solve(LU,scale[:,None]*y)
            xs.append(x)
            if m==6 and count==72 and weight==1.:
                # Independently factor the tall least squares system.
                V=np.vstack((Z/scale[:,None],A[:72]))
                B=np.vstack((b/scale[:,None],g[:72]))
                Q,R=qr(V,mode='economic',overwrite_a=True)
                direct=solve_triangular(R,Q.conj().T@B)
                audit=ratio(direct-x,direct)
                assert audit<1.e-8
    x=np.stack(xs)
    surface=(Z@x-b)/scale[:,None]
    inner=A@x-g
    def energy(y):return np.sum(abs(y)**2,axis=-2)
    return x,np.array(sing),audit,energy(surface),energy(inner[:,:72]),energy(inner[:,72:])

def run(out,tag,grid=None,loc=None,reference=None,dest=HERE):
    t=time.process_time();w=time.perf_counter()
    cost=np.load(out/(tag+'.npz'))
    f=float(cost['MHz']);k=2*np.pi*f/299.792458
    p,ix=geometry(56,True) if grid is None else grid
    M,L=p.shape[:2]
    h=2*L-1
    if loc is None:loc=probes()
    op=operator(out,p,ix,k,loc,5,0)
    tmat=time.process_time()-t
    print('operator',tmat,flush=True)
    test=operator(out,p,ix,k,loc[[0,7,12,23,48,54]],7,1)
    select=op.reshape(49,len(loc),3,h)[:,[0,7,12,23,48,54]].reshape(test.shape)
    err=ratio(test-select,test)
    maxerr=np.max(abs(test-select))
    print('dyadic control',err,maxerr,flush=True)
    b,g,scale=drives(p,ix,k,loc)
    start=time.process_time()
    data=[];diag=[];sing=[];current=[]
    for m,A in enumerate(op):
        Z=np.memmap(out/(tag+'.raw'),mode='r',dtype=complex,shape=(h,h),offset=m*h*h*16)
        # Reflect the negative order into the same system. Circumferential
        # flux j maps to minus flux 1-j, interior vectors reflect at 12°.
        pair=m not in (0,M//2)
        B,G,C=b[m],g[m],b[-m]
        if pair:
            phase=np.ones(h,complex)
            phase[:L]=-np.exp(-2j*np.pi*m/M)
            a=np.deg2rad(24)
            R=np.array([[np.cos(a),np.sin(a),0],[np.sin(a),-np.cos(a),0],[0,0,1]])
            G2=(R@g[-m].reshape(-1,3,b.shape[-1])).reshape(G.shape)
            B=np.hstack([B,phase[:,None]*C])
            G=np.hstack([G,G2])
            C=np.hstack([C,phase[:,None].conj()*b[m]])
        X,S,audit,*energies=fit(Z,B,A,G,scale,m)
        if m==6:
            rel=audit
            print('order 6',rel,S,flush=True)
        amp=-np.sum(C*X,axis=1)/(M*4*np.pi)
        data.append(amp.reshape(len(WEIGHTS),-1,3,3,2).sum(1))
        diag.append(np.array(energies).reshape(3,len(WEIGHTS),-1,18).sum(2))
        current.append(np.sqrt((abs(X)**2).sum(1).reshape(len(WEIGHTS),-1,18).sum(1)))
        sing.append(S)
        del Z
    tsolve=time.process_time()-start
    orders=np.array(data).transpose(1,0,2,3,4)
    if reference is None:
        base=np.load(ROOT/('PO_REVIEW_12/R9/346.npz' if tag=='center' else 'PO_REVIEW_13/R9/wall.npz'))
        reference=base['orders'][:,:3]
    replay=abs(orders[0]-reference).max()
    assert replay<2.e-9,replay
    amp=orders.sum(1)
    print('full, +60',10*np.log10(4*np.pi*abs(amp[:,0,-1])**2),flush=True)
    print('order 6, +60',10*np.log10(4*np.pi*abs(orders[:,6,0,-1])**2),flush=True)
    elapsed=[time.process_time()-t,time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(dest/(tag+'.npz'),MHz=f,weights=WEIGHTS,points=NPTS,locations=loc,
        fields=amp,orders=orders,replay=replay,direct=rel,dyadic=err,maxerr=maxerr,energy=diag,
        current=current,maxsv=sing,build=cost['cost'],solve=elapsed,op_s=tmat,ls_s=tsolve)
    print('complete',tag,elapsed,tsolve,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
