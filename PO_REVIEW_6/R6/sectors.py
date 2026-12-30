"""Retain the four cyclic subspaces of a band joined to modal end pieces."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
from mix import *
HERE=Path(__file__).resolve().parent

def transformation(t,ed,N):
    # Rotate the physical triangles and their local half fluxes together.
    from scipy.spatial import cKDTree
    centers=t.mean(1)
    rot=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
    d,idx=cKDTree(centers).query(centers@rot)
    assert max(d)<1e-10 and len(np.unique(idx))==len(t)
    dist=np.linalg.norm((t@rot)[:,:,None,:]-t[idx,None,:,:],axis=-1)
    assert dist.min(2).max()<1e-10
    hit=np.take_along_axis(ed[idx],dist.argmin(2),axis=1)
    order=np.empty(N,int)
    order[abs(ed)-1]=hit*np.sign(ed)
    np.testing.assert_array_equal(order[abs(ed)-1],hit*np.sign(ed))
    seen=np.zeros(N,bool)
    ids=[]; sign=[]
    for e in range(N):
        if seen[e]:continue
        j,s=e,1
        for _ in range(4):
            assert not seen[j]
            seen[j]=True
            ids.append(j);sign.append(s)
            s*=np.sign(order[j])
            j=abs(order[j])-1
        assert j==e and s==1
    ids=np.array(ids)
    assert len(ids)==N
    return [csr_matrix((np.array(sign)*(1j**k)**(np.arange(N)%4)*.5,(ids,np.arange(N)//4)),shape=(N,N//4)) for k in range(4)]

class Tiled(Mixed):
    def __init__(self,s,pos,M,order):
        # Produce the same table in row strips to avoid a second full copy.
        self.s=s
        self.g=g=gauss_on_generatrix(s.gen,order=order)
        self.T,self.D=interp(g,s.Nn)
        self.G=np.empty((M+2,len(g.rho),len(pos[0])),complex)
        for i in range(0,len(g.rho),40):
            sl=slice(i,i+40)
            self.G[:,sl]=green(g.rho[sl,None],g.z[sl,None],*pos,s.k,M).transpose(2,0,1)

def solve4(key,n,f,M,flip=False,mult=1,pad=1):
    start,cpu=time.perf_counter(),time.process_time()
    def log(*s):print(round(time.perf_counter()-start,2),*s,flush=True)
    t,ed,(a,b,upper,center,width),N=band(key,n,pad,flip,False)
    r=len(center)
    root,xyz=geo.junction(t,ed)
    U=transformation(t,ed,N)
    log('band',len(t),N,N//4)
    L,W=system(fw,t,ed,eye(N,format='csr'),f)
    bands=[(u.T@(u.conj().T@L).T).T for u in U]
    drives=[u.conj().T@W for u in U]
    check=np.linalg.norm(L@U[1]-U[1]@bands[1])/np.linalg.norm(bands[1])
    assert check<2e-8,check
    del L,W
    log('sector projection',check)
    ss,cross=meridians(f,n,mult,a,b,M)
    ends=np.array([ss[0].Nn-1,2*ss[0].Nn])
    R=geo.skin(np.where(upper,a,b))
    pos,proj=source(t,ed,N,fw.q7)
    log('shell',sum(s.Nn-1 for s in ss),'sources',len(pos[0]))
    mixed=[Tiled(s,pos,M,5) for s in ss]
    log('mixed')
    def mode(m):
        j=m%4
        Q=block_diag([s.basis_transform(m) for s in ss],format='csr')
        A=np.block([[ss[0].assemble_mode(m,M),cross.assemble_T(m,M)],
                    [cross.assemble_T(-m,M).T,ss[1].assemble_mode(m,M)]])/(1j*ss[0].k*ss[0].eta)
        V=np.vstack([np.stack([s.rhs_mode(m,90-e,p) for e in EL for p in ['VV','HH']],axis=1) for s in ss])
        V=(V[:,None,:]*np.exp(-1j*m*np.radians(AZ))[None,:,None]).reshape(len(A),-1)
        jp=[h@U[j] for h in proj(m)]
        C=np.vstack([x.matrix(m,*jp) for x in mixed])
        P=np.vstack([-upper.astype(float),(~upper).astype(float)])*np.exp(-1j*m*center)*np.sinc(m*width/(2*np.pi))/(2*np.pi*R)
        P=P@U[j][-r:]
        term=P.conj().T@C[ends]
        bands[j]+=term+P.conj().T@A[np.ix_(ends,ends)]@P
        bands[-j]+=term.T
        drives[j]+=P.conj().T@V[ends]
        C+=A[:,ends]@P
        return Q.conj().T@(A@Q),Q.conj().T@V,Q.conj().T@C
    fixed=np.zeros((len(AZ),len(EL),2),complex)
    out=[]
    bc=0.
    for h in range(M+1):
        Z={m:mode(m) for m in ([0] if h==0 else [h,-h])}
        for m,(A,V,C) in Z.items():
            j=m%4
            _,Vt,Ct=Z[-m]
            lu,ck=factor(A)
            bc=max(bc,ck)
            X=lu_solve(lu,V)
            bands[j]-=Ct.T@lu_solve(lu,C)
            drives[j]-=Ct.T@X
            fixed+=field(Vt,X)
        if h in {8,16,24,32,40,M}:
            amp=fixed.copy()
            J=0
            err=sym=cs=0.
            for j,(B,D) in enumerate(zip(bands,drives)):
                lu,ck=factor(B)
                cs=max(cs,ck)
                I=lu_solve(lu,D)
                err=max(err,np.linalg.norm(B@I-D)/np.linalg.norm(D))
                sym=max(sym,np.linalg.norm(B-bands[-j].T)/np.linalg.norm(B))
                J+=U[j][abs(root)-1]@I
                amp+=field(drives[-j],I)
            coeff=(np.sign(root)[:,None]*J).reshape(len(root),len(AZ),len(EL),2)
            assert err<1.e-8 and sym<1.e-7 and np.isfinite(amp).all()
            log('order',h,cs,err,sym)
            out.append(dict(mode=h,amp=amp,root=coeff,residual=err,sym=sym,cond=cs,body_cond=bc,
                               wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,
                               peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    for s in ss+[cross]:s.close_streaming()
    return dict(**{k:np.array([a[k] for a in out]) for k in out[0]},root_xyz=xyz,projection=check,
       unique=len(pos[0]),rows=N,triangles=len(t),ends=r,meridian=sum(s.Nn-1 for s in ss),seams=[a,b],
       kernel_bytes=sum(x.G.nbytes for x in mixed))

if __name__=='__main__':
    n,f,M=map(int,sys.argv[2:5])
    result=solve4('quad',n,f,M)
    np.savez_compressed(HERE/f'sector_{n}_{f}_{M}.npz',**result)
