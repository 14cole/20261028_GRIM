"""Total electric observation maps in four quarter-turn sectors."""
from pathlib import Path
import ctypes as ct
import subprocess
import time
import numpy as np
from scipy.linalg import lu_solve
from scipy.sparse import block_diag

P=Path(__file__).resolve().parent
H=P.parents[1]
SITES=np.arange(85)
# Far and close triangle orders, meridian order, ring samples.
ORDERS=np.array([8,26,7,256],int)
M=np.arange(-40,41,dtype=np.int32)

def points():
    with np.load(H/'PO_REVIEW_15/R5/standard.npz') as f:
        assert f['loc'].shape==(85,3) and int(f['nfit'])==48
        return np.ascontiguousarray(f['loc'])

def wave(loc,k,az,el):
    a,h=np.meshgrid(np.radians(az),np.radians(el),indexing='ij')
    a,h=a.flatten(),h.flatten()
    ray=np.stack([np.cos(h)*np.cos(a),np.cos(h)*np.sin(a),np.sin(h)],axis=1)
    v=np.stack([np.sin(h)*np.cos(a),np.sin(h)*np.sin(a),-np.cos(h)],axis=1)
    e=np.stack([v,np.stack([-np.sin(a),np.cos(a),np.zeros_like(a)],axis=1)],axis=1)
    np.testing.assert_allclose(np.sum(e*ray[:,None],axis=2),0.,atol=1.e-13)
    val=np.exp(1j*k*(loc@ray.T))[:,None,:,None]*e.transpose(2,0,1)[None]
    return val.reshape(3*len(loc),-1)

def incident(loc,k,az,el):
    # Raising the incident azimuth by a quarter turn multiplies a mode
    # by exp(-i m pi/2). Average with the opposite sign to recover it.
    y=np.stack([wave(loc,k,az+90*q,el) for q in range(4)])
    return np.fft.ifft(y,axis=0)

def library(work):
    so=Path(work)/'probe18.so'
    subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared',P/'probe18.cpp','-o',so],check=True)
    lib=ct.CDLL(str(so.resolve()))
    a=ct.c_void_p;i=ct.c_int;d=ct.c_double
    lib.band_rows.argtypes=[a,a,i,i,a,i,d,i,i,a]
    lib.band_rows.restype=None
    lib.end_rows.argtypes=[a,i,a,i,d,i,i,a,i,i,a]
    lib.end_rows.restype=None
    return lib

def end_block(lib,p,loc,k,seg,ring,modes=M,out=None):
    p=np.ascontiguousarray(p,dtype=float)
    modes=np.ascontiguousarray(modes,dtype=np.int32)
    loc=np.ascontiguousarray(loc,dtype=float)
    assert p.ndim==2 and p.shape[1]==2 and ring%2==0 and loc.shape==(len(loc),3)
    assert modes.ndim==1 and 0<len(modes)<=81 and abs(modes).max()<=40
    shape=(len(modes),3*len(loc),2*len(p))
    if out is None:out=np.zeros(shape,complex)
    width=out.strides[1]//16
    assert out.shape==shape and out.dtype==complex and out.flags.writeable
    assert width>=shape[2] and out.strides==(16*width*shape[1],16*width,16)
    lib.end_rows(p.ctypes.data,len(p),loc.ctypes.data,len(loc),k,seg,ring,modes.ctypes.data,len(modes),
                 width,out.ctypes.data)
    return out

def band_block(lib,t,ed,N,loc,k,far,close):
    t=np.ascontiguousarray(t,dtype=float)
    ed=np.ascontiguousarray(ed,dtype=np.int32)
    loc=np.ascontiguousarray(loc,dtype=float)
    assert loc.shape==(len(loc),3)
    assert ed.shape==t.shape[:2] and t.shape[1:]==(3,3) and abs(ed).max()==N and not (ed==0).any()
    out=np.zeros((3*len(loc),N),complex)
    lib.band_rows(t.ctypes.data,ed.ctypes.data,len(t),N,loc.ctypes.data,len(loc),k,far,close,out.ctypes.data)
    return out

def physical(work,ss,t,ed,U,loc,k):
    lib=library(work)
    far,close,seg,ring=map(int,ORDERS)
    rows=3*len(loc)
    full=band_block(lib,t,ed,U[0].shape[0],loc,k,far,close)
    Hs=np.empty((4,rows,U[0].shape[1]),complex)
    for j,u in enumerate(U):Hs[j]=(u.T@full.T).T
    del full
    # Build both ends into their own column slices of a shared array.
    F=np.zeros((len(M),rows,sum(2*s.Nn for s in ss)),complex)
    off=0
    for s in ss:
        end_block(lib,s.gen.nodes,loc,k,seg,ring,M,F[:,:,off:off+2*s.Nn])
        off+=2*s.Nn
    return Hs,F

class Probe:
    def __init__(self,work,ss,t,ed,U,upper,center,width,R,ends,az,el,loc):
        a,b=time.process_time(),time.perf_counter()
        self.k=ss[0].k
        self.loc=np.ascontiguousarray(loc,dtype=float)
        assert self.loc.shape==(85,3) and np.isfinite(self.loc).all()
        self.inc=incident(self.loc,self.k,np.asarray(az),np.asarray(el))
        assert self.inc.shape==(4,255,108)
        self.H,self.F=physical(work,ss,t,ed,U,self.loc,self.k)
        self.H*=-1.  # Total field is incident minus the solved source potentials.
        self.b=self.inc.copy()
        self.endrows=np.asarray(ends)
        self.c,self.w=center,width
        self.e=np.vstack([-upper.astype(float),(~upper).astype(float)])/(2*np.pi*R)
        self.seams=[u[-len(center):] for u in U]
        self.ss=ss
        self.steps=[];self.checks=[];self.signed=[]
        self.cost=np.array([time.process_time()-a,time.perf_counter()-b])
        print('interior rows',len(self.loc),'sites',self.cost,flush=True)

    def add(self,h,Q,V,C,Vt,Ct,phase,phase_t,lu):
        """Eliminate the two end currents using the same LU as the exterior solve."""
        start,wall=time.process_time(),time.perf_counter()
        assert 0<=h<=40 and h not in self.steps
        self.steps.append(h)
        for m,v,B,p in [(h,V,C,phase)]+([(-h,Vt,Ct,phase_t)] if h else []):
            j=m%4
            self.signed.append(m)
            # At m=±1 the azimuthal component on the axis has opposite
            # imaginary coefficients for opposite signs of m.
            T=Q.conj() if m<0 else Q
            oracle=block_diag([s.basis_transform(m) for s in self.ss],format='csr')
            assert (oracle-T).nnz==0
            F=self.F[m+40]
            FT=(T.T@F.T).T
            # Ordinary transpose, since the negative-mode reduced matrix
            # is the positive matrix transposed without conjugation.
            L=lu_solve(lu,FT.T,trans=1 if m>=0 else 0,check_finite=False).T
            P=(self.e*(np.exp(-1j*m*self.c)*np.sinc(m*self.w/(2*np.pi))))@self.seams[j]
            edge=F[:,self.endrows]@P
            wave=L@v
            response=L@B
            self.b[j]-=(wave[:,None,:]*p[None,:,None]).reshape(self.b[j].shape)
            self.H[j]-=edge-response
            # Compare a direct forward substitution at each signed order
            # including seam interpolation against the adjoint construction.
            rng=np.random.default_rng(m+1800)
            rnd=rng.standard_normal((2,B.shape[1]))
            x=rnd[0]+1j*rnd[1]
            g=p[1]*v[:,2]-B@x
            y=oracle@lu_solve(lu,g,trans=int(m<0),check_finite=False)
            y[self.endrows]+=P@x
            first=F@y
            second=p[1]*wave[:,2]+(edge-response)@x
            self.checks.append(np.linalg.norm(first-second)/np.linalg.norm(first))
        self.cost+=np.array([time.process_time()-start,time.perf_counter()-wall])

    def save(self,path):
        assert self.steps==list(range(41))
        np.testing.assert_array_equal(np.sort(self.signed),M)
        assert max(self.checks)<1.e-8
        self.F=None
        self.ss=None
        np.savez(path,k=self.k,loc=self.loc,sites=SITES,orders=ORDERS,H=self.H,b=self.b,
                 incident=self.inc,adjoint=self.checks,modes=self.signed,cost=self.cost)
        print('interior complete',self.cost,'forward check',max(self.checks),flush=True)
        self.H=None
