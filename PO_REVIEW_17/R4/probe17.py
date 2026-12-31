"""Accumulate the interior electric equations of the invariant quarter-turn sector."""
from pathlib import Path
import ctypes as ct
import subprocess
import time
import numpy as np
from scipy.linalg import lu_solve

P=Path(__file__).resolve().parent
H=P.parents[1]
SITES=np.arange(48,85)
# far and close triangles, end segment order and ring count
ORDERS=np.array([[5,15,4,160],[8,26,7,256]],int)

def points():
    with np.load(H/'PO_REVIEW_15/R5/standard.npz') as f:
        assert f['loc'].shape==(85,3) and int(f['nfit'])==48
        return np.ascontiguousarray(f['loc'][SITES])

def incident(loc,k,az,el):
    # Project a unit plane wave onto the invariant sector by rotating
    # the direction and polarization together through all four copies.
    val=0.
    for corner in range(4):
        a,h=np.meshgrid(np.radians(az+90*corner),np.radians(el),indexing='ij')
        a,h=a.flatten(),h.flatten()
        ray=np.stack([np.cos(h)*np.cos(a),np.cos(h)*np.sin(a),np.sin(h)],axis=1)
        v=np.stack([np.sin(h)*np.cos(a),np.sin(h)*np.sin(a),-np.cos(h)],axis=1)
        e=np.stack([v,np.stack([-np.sin(a),np.cos(a),np.zeros_like(a)],axis=1)],axis=1)
        np.testing.assert_allclose(np.sum(e*ray[:,None],axis=2),0.,atol=1.e-13)
        val=val+np.exp(1j*k*(loc@ray.T))[:,None,:,None]*e.transpose(2,0,1)[None]
    return val.reshape(3*len(loc),-1)/4

def library(work):
    so=Path(work)/'probe17.so'
    subprocess.run(['g++','-std=c++17','-O3','-fPIC','-shared',P/'probe17.cpp','-o',so],check=True)
    lib=ct.CDLL(str(so.resolve()))
    a=ct.c_void_p;i=ct.c_int;d=ct.c_double
    lib.band_rows.argtypes=[a,a,i,i,a,i,d,i,i,a]
    lib.band_rows.restype=None
    lib.end_rows.argtypes=[a,i,a,i,d,i,i,a]
    lib.end_rows.restype=None
    return lib

def end_block(lib,p,loc,k,seg,ring):
    p=np.ascontiguousarray(p,dtype=float)
    assert p.ndim==2 and p.shape[1]==2 and ring%2==0
    out=np.zeros((21,3*len(loc),2*len(p)),complex)
    lib.end_rows(p.ctypes.data,len(p),loc.ctypes.data,len(loc),k,seg,ring,out.ctypes.data)
    return out

def band_block(lib,t,ed,N,loc,k,far,close):
    t=np.ascontiguousarray(t,dtype=float)
    ed=np.ascontiguousarray(ed,dtype=np.int32)
    assert ed.shape==t.shape[:2] and t.shape[1:]==(3,3) and abs(ed).max()==N
    out=np.zeros((3*len(loc),N),complex)
    lib.band_rows(t.ctypes.data,ed.ctypes.data,len(t),N,loc.ctypes.data,len(loc),k,far,close,out.ctypes.data)
    return out

def physical(work,ss,t,ed,U,loc,k):
    lib=library(work)
    band=[];ends=[]
    for far,close,seg,ring in ORDERS:
        full=band_block(lib,t,ed,U.shape[0],loc,k,far,close)
        band.append((U.T@full.T).T)
        del full
        a=np.concatenate([end_block(lib,s.gen.nodes,loc,k,seg,ring) for s in ss],axis=2)
        ends.append(a)
    # Stack both integration orders into one call to the same adjoint.
    return np.vstack(band),np.concatenate(ends,axis=1)

class Probe:
    def __init__(self,work,ss,t,ed,U,upper,center,width,R,ends,az,el):
        a,b=time.process_time(),time.perf_counter()
        self.k=ss[0].k
        self.loc=points()
        self.inc=incident(self.loc,self.k,np.asarray(az),np.asarray(el))
        self.band,self.H=physical(work,ss,t,ed,U,self.loc,self.k)
        self.dep=np.zeros_like(self.band)
        self.wave=np.zeros((len(self.band),self.inc.shape[1]),complex)
        self.trace=np.zeros_like(self.band)
        self.endrows=np.asarray(ends)
        self.c,self.w=center,width
        self.e=np.vstack([-upper.astype(float),(~upper).astype(float)])/(2*np.pi*R)
        self.seams=U[-len(center):]
        self.steps=[];self.checks=[]
        self.cost=np.array([time.process_time()-a,time.perf_counter()-b])
        print('interior rows',len(self.loc),'sites',self.cost,flush=True)

    def add(self,h,Q,V,C,Vt,Ct,phase,phase_t,lu):
        """At h divisible by four use both signed end currents.

        The negative mode has the transposed reduced end matrix. In this
        sector m=0,±4,...,±40 the basis transform is real and even in m.
        """
        start,wall=time.process_time(),time.perf_counter()
        assert h%4==0 and 0<=h<=40 and h not in self.steps
        self.steps.append(h)
        for m,v,B,p in [(h,V,C,phase)]+([(-h,Vt,Ct,phase_t)] if h else []):
            F=self.H[m//4+10]
            M=(Q.T@F.T).T
            # M A^{-1} or M A^{-T} without storing hundreds of end solutions.
            L=lu_solve(lu,M.T,trans=1 if m>=0 else 0,check_finite=False).T
            P=(self.e*(np.exp(-1j*m*self.c)*np.sinc(m*self.w/(2*np.pi))))@self.seams
            edge=F[:,self.endrows]@P
            wave=L@v
            response=L@B
            self.wave+=(wave[:,None,:]*p[None,:,None]).reshape(self.wave.shape)
            self.dep+=response
            self.trace+=edge
            # Compare a direct forward substitution at each signed order
            # including seam interpolation against the adjoint construction.
            rng=np.random.default_rng(m+1700)
            rnd=rng.standard_normal((2,B.shape[1]))
            x=rnd[0]+1j*rnd[1]
            g=p[1]*v[:,2]-B@x
            y=Q@lu_solve(lu,g,trans=int(m<0),check_finite=False)
            y[self.endrows]+=P@x
            first=F@y
            second=p[1]*wave[:,2]+(edge-response)@x
            self.checks.append(np.linalg.norm(first-second)/np.linalg.norm(first))
        self.cost+=np.array([time.process_time()-start,time.perf_counter()-wall])

    def save(self,path):
        assert self.steps==list(range(0,41,4))
        np.savez(path,k=self.k,loc=self.loc,sites=SITES,orders=ORDERS,
                 band=self.band,wave=self.wave,dep=self.dep,trace=self.trace,incident=self.inc,
                 adjoint=self.checks,cost=self.cost)
        print('interior complete',self.cost,'forward check',max(self.checks),flush=True)
        self.H=None
