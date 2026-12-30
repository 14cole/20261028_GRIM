"""Couple an exterior triangle band with two unmodified, open GHOST pieces."""
import sys,time,resource
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix,eye,block_diag
from scipy.linalg import lu_solve
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE.parent/'R1'),str(ROOT/'PO_REVIEW_4/R2'),str(ROOT/'tools/GHOST'),sys.argv[1]]
import geometry as geo
from geometry import R,AZ,EL
from fixtures import system,field,factor
from coupled import green,interp,fw,BorPecSolver,gauss_on_generatrix
from ghost_backend.bor.solver import BorCrossOperators

def band(key,n,offset,flip,bare):
    # Keep the closed fin surface above its footprint, and real wall up to two rings.
    t=geo.exterior(key,n,flip,bare=bare)
    l,u=geo.CASES[key][3:5]
    b,a=l*.001-offset*.01/n,u*.001+offset*.01/n
    assert -.03+1e-7<b<a<.03-1e-7
    fin=np.linalg.norm(t[:,:,:2],axis=2).max(axis=1)>R+1.e-9
    t=t[fin | ((t[:,:,2].min(1)>b-1.e-9)&(t[:,:,2].max(1)<a+1.e-9))]
    v,ix=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
    ix=ix.reshape(-1,3)
    pair=np.stack([np.roll(ix,1,1),np.roll(ix,-1,1)],2).reshape(-1,2)
    sides,idx,cnt=np.unique(np.sort(pair,axis=1),axis=0,return_inverse=True,return_counts=True)
    idx=idx.ravel()
    seam=cnt==1
    assert cnt.max()==2 and seam.sum()==24*n
    perm=np.empty(len(cnt),int)
    perm[np.argsort(seam,kind='stable')]=np.arange(1,len(cnt)+1)
    ed=perm[idx]*np.where(seam[idx],1,np.sign(pair[:,0]-pair[:,1]))
    ed=np.ascontiguousarray(ed.reshape(-1,3),np.int32)
    assert np.all(np.bincount(abs(ed.ravel()),weights=np.sign(ed.ravel()))[1:]==np.sort(seam))
    p=v[sides[seam]]
    assert np.max(abs(np.linalg.norm(p[:,:,:2],axis=2)-R))<1.e-9
    upper=p[:,:,2].mean(1)>0.5*(a+b)
    assert np.allclose(p[:,:,2],np.where(upper,a,b)[:,None])
    xy=p[:,:,:2].mean(axis=1)
    center=np.arctan2(xy[:,1],xy[:,0])
    width=2*np.arcsin(np.linalg.norm(p[:,1,:2]-p[:,0,:2],axis=1)/(2*R))
    for mask in (upper,~upper):np.testing.assert_allclose(width[mask].sum(),2*np.pi,atol=1.e-7)
    return t,ed,(a,b,upper,center,width),len(cnt)

def meridians(f,h,a,b,M):
    top=np.linspace(.03,a,round((.03-a)/h)+1)
    low=np.linspace(b,-.03,round((.03+b)/h)+1)
    rad=np.linspace(0,R,round(R/h)+1)
    nodes=[[(x,.03) for x in rad[:-1]]+[(R,y) for y in top],
           [(R,y) for y in low]+[(x,-.03) for x in rad[-2::-1]]]
    ss=[BorPecSolver(p,f*1.e9) for p in nodes]
    for s in ss:
        s.enable_streaming(M,efie=True,mfie=False,workers=1,tile_budget_gb=.04)
        s.prepare_operators(M,efie=True,mfie=False,workers=1)
    cross=BorCrossOperators(*ss,need_p=False)
    cross.enable_streaming(M,workers=1,tile_budget_gb=.04)
    cross.prepare(M,workers=1)
    return ss,cross

def source(t,ed,N,q):
    x=np.einsum('qa,tac->tqc',q[:,:3],t)
    delta=(x[:,:,None,:]-t[:,None,:,:])*q[None,:,None,3,None]/2
    r=np.linalg.norm(x[:,:,:2],axis=2)
    c,u=(x[:,:,j,None]/r[:,:,None] for j in (0,1))
    jr=c*delta[...,0]+u*delta[...,1]
    jp=-u*delta[...,0]+c*delta[...,1]
    jz=delta[...,2]
    d=np.broadcast_to(q[None,:,None,3],jr.shape)
    pos=np.column_stack([r.ravel(),x[:,:,2].ravel()])
    # Axisymmetry allows sharing kernels at repeated (rho,z) quadrature points.
    unique,idx,inv=np.unique(pos.round(13),axis=0,return_index=True,return_inverse=True)
    phi=np.arctan2(x[:,:,1],x[:,:,0])
    index=np.broadcast_to(ed[:,None,:],jr.shape)
    row=np.repeat(inv.ravel(),3)
    col=abs(index.ravel())-1
    def projection(m):
        weights=np.exp(-1j*m*phi[:,:,None])*np.sign(index)
        return [csr_matrix(((a*weights).ravel(),(row,col)),shape=(len(idx),N)) for a in [jr,jp,jz,d]]
    return pos[idx].T,projection

class Mixed:
    def __init__(self,s,pos,M,order):
        self.s=s
        self.g=g=gauss_on_generatrix(s.gen,order=order)
        self.T,self.D=interp(g,s.Nn)
        self.G=green(g.rho[:,None],g.z[:,None],*pos,s.k,M).transpose(2,0,1).copy()
    def matrix(self,m,jr,jp,jz,d):
        # Test exp(-im phi). The scalar kernel includes the angular integral.
        g,T,D,k=self.g,self.T,self.D,self.s.k
        gl,gr=self.G[abs(m-1)],self.G[abs(m+1)]
        gc,gs=(gl+gr)/2,(gl-gr)/(2j)
        G=self.G[abs(m)]
        t=T@((g.rho*g.trho)[:,None]*gc)@jr+T@((g.rho*g.trho)[:,None]*gs)@jp
        t+=T@((g.rho*g.tz)[:,None]*G)@jz-(D@G@d)/k**2
        p=T@(-g.rho[:,None]*gs)@jr+T@(g.rho[:,None]*gc)@jp+(1j*m/k**2)*(T@G@d)
        return np.vstack([t,p])

def solve(key,n,f,offset=1,M=32,mult=1,quality=0,flip=False,bare=False,control=False,audit=None):
    start,cpu=time.perf_counter(),time.process_time()
    def log(*a):print(round(time.perf_counter()-start,2),*a,flush=True)
    t,ed,(a,b,upper,center,width),N=band(key,n,offset,flip,bare)
    r=len(center)
    root,xyz=geo.junction(t,ed)
    assert bare or len(root)==geo.CASES[key][0]*(4*n+2*geo.layout(key,n)[2])
    log('band',N,len(t),r,len(root))
    L,W=system(fw,t,ed,eye(N,format='csr'),f,quality)
    if audit is not None:audit.update(local=L.copy(),drive=W.copy(),idx=root,blocks={})
    ss,cross=meridians(f,.01/(n*mult),a,b,M)
    ends=np.array([ss[0].Nn-1,2*ss[0].Nn])
    log('self blocks',ends)
    pos,proj=source(t,ed,N,fw.quad(4) if quality else fw.q7)
    mixed=[Mixed(s,pos,M,8 if quality else 5) for s in ss]
    log('mixed',len(pos[0]))
    def mode(m):
        Q=block_diag([s.basis_transform(m) for s in ss],format='csr')
        A=np.block([[ss[0].assemble_mode(m,M),cross.assemble_T(m,M)],
                    [cross.assemble_T(-m,M).T,ss[1].assemble_mode(m,M)]])/(1j*ss[0].k*ss[0].eta)
        V=np.vstack([np.stack([s.rhs_mode(m,90-e,p) for e in EL for p in ['VV','HH']],axis=1) for s in ss])
        V=(V[:,None,:]*np.exp(-1j*m*np.radians(AZ))[None,:,None]).reshape(len(A),-1)
        jp=proj(m)
        C=np.vstack([x.matrix(m,*jp) for x in mixed])
        # Positive half-RWG flux leaves the triangular band. Meridian runs
        # downward on both pieces, so the upper trace coefficient is negative.
        P=np.vstack([-upper.astype(float),(~upper).astype(float)])*np.exp(-1j*m*center)*np.sinc(m*width/(2*np.pi))/(2*np.pi*R)
        if not m:np.testing.assert_allclose(2*np.pi*R*(P[1]-P[0]),1.)
        if audit is not None:audit['blocks'][m]=(A,C.copy(),Q,V,ends,P)
        L[-r:,:]+=P.conj().T@C[ends]
        L[:,-r:]+=C[ends].T@P.conj()
        L[-r:,-r:]+=P.conj().T@A[np.ix_(ends,ends)]@P
        W[-r:]+=P.conj().T@V[ends]
        C[:,-r:]+=A[:,ends]@P
        return Q.conj().T@(A@Q),Q.conj().T@V,Q.conj().T@C
    fixed=np.zeros((len(AZ),len(EL),2),complex)
    records=[]
    controls={}
    cond=0.
    for h in range(M+1):
        Z={m:mode(m) for m in ([0] if h==0 else [h,-h])}
        for m,(A,V,C) in Z.items():
            _,Vt,Ct=Z[-m]
            lu,ck=factor(A)
            cond=max(cond,ck)
            X=lu_solve(lu,V)
            L-=Ct.T@lu_solve(lu,C)
            W-=Ct.T@X
            fixed+=field(Vt,X)
        if h in {8,16,24,32,48,64,M}:
            lu,cs=factor(L)
            I=lu_solve(lu,W)
            err=np.linalg.norm(L@I-W)/np.linalg.norm(W)
            sym=np.linalg.norm(L-L.T)/np.linalg.norm(L)
            amp=fixed+field(W,I)
            coeff=(np.sign(root)[:,None]*I[abs(root)-1]).reshape(len(root),len(AZ),len(EL),2)
            assert err<1.e-8 and sym<1.e-7 and np.isfinite(I).all()
            if h==M:
                shut=fixed+field(W[:-r],lu_solve(factor(L[:-r,:-r])[0],W[:-r]))
                if control:
                    # Exact zero-flux constraint at the FIN root, retaining
                    # all other interactions and both artificial ring seams.
                    idx=abs(root)-1
                    U=np.zeros((N,len(root)),complex)
                    U[idx,np.arange(len(root))]=1
                    Y=lu_solve(lu,U)
                    fixed_root=I-Y@np.linalg.solve(Y[idx],I[idx])
                    constraint=np.linalg.norm(fixed_root[idx])/np.linalg.norm(I)
                    assert constraint<1.e-10
                    controls.update(root_zero=fixed+field(W,fixed_root),constraint=constraint)
                    if n==2:
                        keep=np.ones(N,bool)
                        keep[idx]=False
                        small=lu_solve(factor(L[keep][:,keep])[0],W[keep])
                        check=np.linalg.norm(small-fixed_root[keep])/np.linalg.norm(small)
                        assert check<1.e-10
                        controls.update(check=check)
            log('cut',h,cs,err,sym)
            records.append(dict(mode=h,amp=amp,root=coeff,residual=err,sym=sym,cond=cs,body_cond=cond,
                                wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,
                                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    for s in ss+[cross]:s.close_streaming()
    return dict(**{k:np.array([a[k] for a in records]) for k in records[0]},**controls,blocked=shut,root_xyz=xyz,
                rows=N,triangles=len(t),ends=r,meridian=sum(s.Nn-1 for s in ss),seams=[a,b])
if __name__=='__main__':
    for job in sys.argv[2:]:
        key,n,f,offset,M,mult,*options=job.split('/')
        ans=solve(key,int(n),int(f),int(offset),int(M),int(mult),int('fine' in options),
                  'flip' in options,'bare' in options,'control' in options)
        np.savez_compressed(HERE/('band_'+job.replace('/','_')+'.npz'),**ans)
