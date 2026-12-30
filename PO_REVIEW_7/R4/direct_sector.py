"""Mixed PEC band with signed sector assembly and opposed-mode elimination."""
from pathlib import Path
import ctypes as ct
import sys
import resource
import time
import numpy as np
from scipy.fft import dct
from scipy.sparse import block_diag
from scipy.linalg import lu_solve

HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_6'
sys.path.insert(0,str(PREV/'R7'))
import long
long.configure()
import sectors as s
from ghost_backend.bor.kernels import modal_kernels_near
from mix import fw,geo,fixtures

orbit=ct.CDLL(str(Path(sys.argv[1]).resolve()/'orbit.so')).orbit
orbit.argtypes=[*fw.fill.argtypes,ct.c_void_p,ct.c_int]
orbit.restype=None


def fundamental(t,ed,N,f,U,az,el,accurate=False):
    # Number signed RWG orbits so the first block touches one contiguous sector.
    count=N//4
    idx=U[0].indices
    sign=np.sign(U[0].data.real).astype(int)
    unit=U[1].data*2*sign
    pos=np.rint(np.angle(unit)*2/np.pi).astype(int)%4
    assert np.max(abs(unit-1j**pos))<1.e-13
    side=(t[:,[1,2,0]]+t[:,[2,0,1]]).reshape(-1,3)/2
    representative=np.empty((N,3))
    representative[abs(ed.ravel())-1]=side
    angles=np.arctan2(representative[:,1],representative[:,0])
    first=((angles+np.deg2rad(33))%(2*np.pi))<np.pi/2
    assert np.array_equal(np.sort(idx[first]),np.arange(count))
    start=pos[first][np.argsort(idx[first])]
    offset=(pos-start[idx])%4
    perm=np.ascontiguousarray(sign*(idx+1+offset*count),dtype=np.int32)
    assert np.array_equal(np.sort(abs(perm)),np.arange(1,N+1))
    far,near,hi=(fw.q7,fw.quad(5),fw.quad(12)) if accurate else (fw.q3,fw.q7,fw.quad(8))
    k=2*np.pi*f/.299792458
    z=np.zeros((count,4,count),complex)
    assert t.flags.c_contiguous and ed.flags.c_contiguous and t.dtype==float and ed.dtype==np.int32
    orbit(t.ctypes.data,len(t),N,ed.ctypes.data,far.ctypes.data,len(far),near.ctypes.data,len(near),
          hi.ctypes.data,len(hi),k,z.ctypes.data,perm.ctypes.data,count)
    bands=[]
    for j in range(4):
        phase=1j**(j*start)
        value=z[:,0].copy()
        for r in range(1,4):
            value+=z[:,r]*(1j**(j*r))
        value*=phase[None,:]
        value*=phase.conj()[:,None]
        bands.append(value)
    del z
    error=max(np.linalg.norm(x-bands[-j].T)/np.linalg.norm(x) for j,x in enumerate(bands))
    assert error<2.e-9,error
    d,v,h=fw.grid(az,el)
    B=np.zeros((N,len(d),2),complex)
    for a,b,c,w in (fw.quad(5) if accurate else fw.q7):
        x=t[:,0]*a+t[:,1]*b+t[:,2]*c
        phase=np.exp(1j*k*(x@d.T))*w*.5
        for j in range(3):
            e=ed[:,j]
            for pol,F in enumerate([v,h]):
                np.add.at(B[:,:,pol],abs(e)-1,((x-t[:,j])@F.T)*phase*np.sign(e[:,None]))
    return bands,[u.conj().T@B.reshape(N,-1) for u in U],error


def rings(r,z,rp,zp,k,M):
    r,z,rp,zp=[v.ravel() for v in np.broadcast_arrays(r,z,rp,zp)]
    rr=r*rp
    delta=(r-rp)**2+(z-zp)**2
    close=delta<.04*rr
    far=delta>=.49*rr
    out=np.empty((len(r),M+2),complex)
    # The distance is even in azimuth. DCT-I includes both endpoints once.
    for mask,n in [(close,0),(~close&~far,112),(far,64 if M>24 else 48)]:
        ix=np.flatnonzero(mask)
        if not n:
            if len(ix):out[ix]=modal_kernels_near(r[ix],z[ix],rp[ix],zp[ix],k,M)
            continue
        step=4*np.sin(np.pi*np.arange(n+1)/(2*n))**2
        for i in range(0,len(ix),4096):
            u=ix[i:i+4096]
            dist=np.sqrt(delta[u,None]+rr[u,None]*step)
            out[u]=dct(np.exp(-1j*k*dist)/dist,type=1,axis=1)[:,:M+2]/(4*n)
    return out


class Table(s.Mixed):
    def __init__(self,shell,pos,M,order=5):
        self.s=shell
        self.g=g=s.gauss_on_generatrix(shell.gen,order=order)
        self.T,self.D=s.interp(g,shell.Nn)
        self.G=np.empty((M+2,len(g.rho),len(pos[0])),complex)
        for i in range(0,len(g.rho),24):
            sl=slice(i,i+24)
            self.G[:,sl]=rings(g.rho[sl,None],g.z[sl,None],*pos,shell.k,M).T.reshape(M+2,-1,len(pos[0]))


def solve(n,f,M,refine=0,flip=False,accurate=False,all_angles=False,bare=False,cap2=None):
    start,cpu=time.perf_counter(),time.process_time()
    def log(*args):
        print(round(time.process_time()-cpu,2),*args,round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),flush=True)
    abbr=not all_angles
    az=geo.AZ[:18] if abbr else geo.AZ
    el=geo.EL
    na=len(az)
    t,ed,(a,b,upper,center,width),N=s.band('full',n,1,flip,bare)
    root,xyz=geo.junction(t,ed) if not bare else (np.empty(0,int),np.empty((0,2,3)))
    U=s.transformation(t,ed,N)
    log('band',len(t),N)
    bands,drives,err_t=fundamental(t,ed,N,f,U,az,el,accurate)
    log('projected',err_t)
    assembly=time.process_time()-cpu
    # Same seams when refine changes. The rest of the profile is resampled independently.
    def profile(_):
        p=long.profile(refine)
        p=p[(p[:,1]<b-1e-9)|(p[:,1]>a+1e-9)]
        mid=np.array([[float(long.radius(z)),z] for z in (b,a)])
        return np.vstack([p[p[:,1]<b],mid,p[p[:,1]>a]])
    if refine:geo.profile=profile
    try:ss,cross=s.meridians(f,n,1,a,b,M)
    finally:geo.profile=long.profile
    ends=np.array([ss[0].Nn-1,2*ss[0].Nn])
    R=geo.skin(np.where(upper,a,b))
    pos,proj=s.source(t,ed,N,fw.q7)
    log('shell',sum(o.Nn-1 for o in ss),'sources',len(pos[0]))
    mixed=[Table(o,pos,M) for o in ss]
    log('tables')
    bc=0.
    fixed=np.zeros((1,len(el),2),complex)
    out=[]
    def mode(m,A):
        j=m%4
        Q=block_diag([o.basis_transform(m) for o in ss],format='csr')
        v=np.vstack([np.stack([o.rhs_mode(m,90-e,p) for e in el for p in ['VV','HH']],axis=1) for o in ss])
        jp=[h@U[j] for h in proj(m)]
        C=np.vstack([x.matrix(m,*jp) for x in mixed])
        P=np.vstack([-upper.astype(float),(~upper).astype(float)])*np.exp(-1j*m*center)*np.sinc(m*width/(2*np.pi))/(2*np.pi*R)
        P=P@U[j][-len(center):]
        # P has only two rows. Add seam terms to the affected rows and columns.
        loc=np.flatnonzero(np.any(P!=0,axis=0))
        P=P[:,loc]
        term=P.conj().T@C[ends]
        bands[j][loc,:]+=term
        bands[-j][:,loc]+=term.T
        bands[j][np.ix_(loc,loc)]+=P.conj().T@A[np.ix_(ends,ends)]@P
        phase=np.exp(-1j*m*np.radians(az))
        drives[j][loc]+=(phase[None,:,None]*(P.conj().T@v[ends])[:,None,:]).reshape(len(loc),-1)
        C[:,loc]+=A[:,ends]@P
        return Q,Q.conj().T@v,Q.conj().T@C,phase
    def rhs(j,coupling,X,phase):
        v=coupling.T@X
        drives[j]-=(v[:,None,:]*phase[None,:,None]).reshape(len(v),-1)
    for h in range(M+1):
        j=h%4
        A=np.block([[ss[0].assemble_mode(h,M),cross.assemble_T(h,M)],
                    [cross.assemble_T(-h,M).T,ss[1].assemble_mode(h,M)]])/(1j*ss[0].k*ss[0].eta)
        Q,V,C,phase=mode(h,A)
        _,Vt,Ct,phase_t=mode(-h,A.T) if h else (Q,V,C,phase)
        lu,ck=s.factor(Q.conj().T@(A@Q))
        bc=max(bc,ck)
        X=lu_solve(lu,V)
        update=Ct.T@lu_solve(lu,C)
        bands[j]-=update
        rhs(j,Ct,X,phase)
        fixed-=(2 if h else 1)*np.sum(Vt*X,axis=0).reshape(fixed.shape)/(4*np.pi)
        if h:
            bands[-j]-=update.T
            rhs(-j,C,lu_solve(lu,Vt,trans=1),phase_t)
        del update,C,Ct,A,lu
        if h not in {M,cap2}:continue
        amp=np.broadcast_to(fixed,(na,len(el),2)).copy()
        J=0
        err=sym=cs=0.
        for l,(B,D) in enumerate(zip(bands,drives)):
            lu,ck=s.factor(B)
            cs=max(cs,ck)
            I=lu_solve(lu,D)
            err=max(err,np.linalg.norm(B@I-D)/np.linalg.norm(D))
            sym=max(sym,np.linalg.norm(B-bands[-l].T)/np.linalg.norm(B))
            J+=U[l][abs(root)-1]@I
            amp-=np.sum(drives[-l]*I,axis=0).reshape(amp.shape)/(4*np.pi)
            del lu,I
        assert err<1e-8 and sym<1e-8 and np.isfinite(amp).all()
        coeff=(np.sign(root)[:,None]*J).reshape(len(root),na,len(el),2)
        if abbr:amp=np.tile(amp,(4,1,1))
        log('order',h,err,sym)
        out.append(dict(mode=h,amp=amp,root=coeff,residual=err,sym=sym,cond=cs,body_cond=bc,
                        wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,
                        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    for o in ss+[cross]:o.close_streaming()
    return dict(**{k:np.array([a[k] for a in out]) for k in out[0]},root_xyz=xyz,projection=err_t,
          unique=len(pos[0]),rows=N,triangles=len(t),ends=len(center),meridian=sum(o.Nn-1 for o in ss),seams=[a,b],
          kernel_bytes=sum(x.G.nbytes for x in mixed),assembly_cpu_s=assembly,
          band_mm=1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2).max())


if __name__=='__main__':
    n,f,M=map(int,sys.argv[2:5])
    data=solve(n,f,M,cap2=M-8)
    np.savez_compressed(HERE/f'sector_{n}_{f}.npz',**data)
