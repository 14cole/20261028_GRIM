"""Disk-backed cyclic whole-conductor EFIE, preserving the connected fin roots."""
from pathlib import Path
import sys,time,resource,tempfile
import numpy as np
from scipy.fft import fft,ifft
from scipy.linalg import qr,solve_triangular
from scipy.sparse import csr_matrix

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import mesh,whole
M=96
def make(root_count,span,target_n,compact=False):
    base=mesh.profile
    def fixed(n,compact=False):
        line,lo=base(n,compact)
        if compact or n==target_n:return line,lo
        front,_=base(target_n)
        return np.vstack([line[line[:,1]<=.254],front[front[:,1]>.254]]),lo
    try:
        mesh.profile=fixed
        z=mesh.make(root_count,M,False,compact=compact,radial=span)
    finally:mesh.profile=base
    shell,ix,arm,ie,touched,meta=z
    assert meta['span_cells']==span
    aft,_,aa,ii,_,_=mesh.make(root_count,M,False,compact=compact,radial=span)
    np.testing.assert_array_equal(aa,arm)
    np.testing.assert_array_equal(ii,ie)
    nfix=np.sum(aft[0,:,2,2]<=.254) if not compact else aft.shape[1]
    np.testing.assert_array_equal(aft[:,:nfix],shell[:,:nfix])
    meta.update(root_count=root_count,span=span,target_n=target_n,frozen=nfix,compact=compact)
    return z

def slab(file,shape,mode,j):
    n=np.prod(shape,dtype=np.int64)
    return np.memmap(file,mode=mode,dtype=np.complex128,offset=int(16*n*j),shape=shape)

def build_wall(stream,p,i,k,h,rule,chunk=80):
    # Assembly by testing slabs. Store the blocks for m=0..M/2.
    L=p.shape[1]
    stream.truncate((M//2+1)*h*h*16)
    for lo in range(0,L,chunk):
        sub=slice(lo,lo+chunk)
        ids=np.unique(abs(i[0,sub]));ids=ids[ids>0]
        local=np.sign(i[0,sub])*(np.searchsorted(ids,abs(i[0,sub]))+1)
        raw=whole.matrix(p[0,sub],local,p,i,k,rule).reshape(len(ids),M,h)
        inside=(ids<=h).sum()
        rows=ids[:inside]-1
        order=np.searchsorted(rows,ids[inside:]-h-1)
        np.testing.assert_array_equal(rows[order],ids[inside:]-h-1)
        raw[order]+=np.roll(raw[inside:],-1,axis=1)
        a=fft(raw[:inside],axis=1,overwrite_x=True)
        for m in range(49):
            v=slab(stream,(h,h),'r+',m)
            v[rows]+=a[:,(-m)%M]
            del v
        del a,raw

def build_cross(stream,arm,ie,p,i,k,h,K,rule,chunk=64):
    # A single fin with the wall halves of all shared fluxes. Multiple
    # panels, possibly in different slabs, contribute to the same DOF.
    stream.truncate(M*K*h*16)
    for lo in range(0,len(arm),chunk):
        sub=slice(lo,lo+chunk)
        ids=np.unique(abs(ie[sub]));ids=ids[ids>0]
        local=np.sign(ie[sub])*(np.searchsorted(ids,abs(ie[sub]))+1)
        raw=whole.matrix(arm[sub],local,p,i,k,rule).reshape(len(ids),M,h)
        b=fft(raw,axis=1,overwrite_x=True)
        for m in range(M):
            v=slab(stream,(K,h),'r+',m)
            v[ids-1]+=b[:,m]
            del v
        del b,raw

def reduce_cross(C,rng,exact):
    h,K=C.shape
    if exact or min(h,K)<100:
        return C,np.eye(K,dtype=complex),0.
    # Signed bucket projection selects representative rows of C. Solve
    # with columns L, using C ~= L @ B. Audit with fresh Gaussian vectors.
    for w in (160,256,384,560):
        w=min(w,K)
        sketch=csr_matrix((rng.choice([-1.,1.],K),(rng.permutation(K)%w,np.arange(K))),shape=(w,K))
        _,R,perm=qr(sketch@C.T,mode='economic',pivoting=True,check_finite=False)
        rank=int(np.sum(abs(np.diag(R))>abs(R[0,0])*2.e-12))
        if rank>=w-15:continue
        L=solve_triangular(R[:rank,:rank],R[:rank],check_finite=False).T[np.argsort(perm)]
        B=C[perm[:rank]]
        y=rng.standard_normal((K,10))
        err=whole.relative(L@(B@y),C@y)
        if err<5.e-10:return L,B,err
    raise ArithmeticError(('increase projection dimension',rank,err if 'err' in locals() else None))

def run(path,root_count,span,target_n,compact=False,rule=(2,4,6),exact=False,f=10):
    whole.library(path)
    t,w=time.process_time(),time.perf_counter()
    steps=[]
    def log(s):
        steps.append([time.process_time()-t,time.perf_counter()-w,whole.rss()])
        print(s,np.round(steps[-1],2),flush=True)
    p,i,arm,ie,touched,meta=make(root_count,span,target_n,compact)
    print(meta,flush=True)
    az=np.arange(0,90,5);el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    k=2*np.pi*f/.299792458
    L=p.shape[1];h=2*L-1;K=int(abs(ie).max());q=len(touched);n=K+q;nc=len(e)
    diag=[];sym=[];ranks=[]
    rng=np.random.default_rng(1201)
    root_ids=np.unique(abs(ie[-meta['root_edges']//4:]))[1:]-1
    assert len(root_ids)==meta['root_edges']//4 and i.max()==M*h
    with tempfile.TemporaryFile() as wall,tempfile.TemporaryFile() as cross:
        build_wall(wall,p,i,k,h,rule)
        log('wall')
        b=fft(whole.drive(p,i,d,e,k).reshape(M,h,-1),axis=0,overwrite_x=True)
        log('drive')
        build_cross(cross,arm,ie,p,i,k,h,K,rule)
        disk=wall.seek(0,2)+cross.seek(0,2)
        S=np.zeros((4,n,n),complex)
        a=np.zeros((4,n,nc),complex)
        for j in range(4):
            S[j,:K,:K]=whole.matrix(arm,ie,mesh.rotate(arm,j),ie,k,rule)
            a[j,:K]=whole.drive(mesh.rotate(arm,j),ie,d,e,k)
        a=fft(a,axis=0,overwrite_x=True)
        S=ifft(S,axis=0,overwrite_x=True)*4
        log('arms')
        def link(m):
            C=slab(cross,(K,h),'r',m%M).T
            Y,B,err=reduce_cross(C,rng,exact)
            r=B.shape[0]
            D=np.zeros((h,r+q),complex);D[:,:r]=Y
            D[touched%h,r+np.arange(q)]=np.exp(-2j*np.pi*m*(touched//h)/M)/k
            # Keep constraints on the filled footprint exact.
            E=np.zeros((r+q,n),complex);E[:r,:K]=B;E[r:,K:]=np.eye(q)
            ranks.append([m%M,r,err])
            return D,E
        bare_modes=np.zeros((49,nc),complex)
        # Store Schur drives by individual signed mode for a second
        # decomposition of the field. The final four sectors remain coupled.
        u=np.zeros((M,n,nc),complex)
        for m in range(49):
            block=slab(wall,(h,h),'r',m)
            paired=m not in (0,48)
            F,U=link(m)
            G,V=link(-m) if paired else (F,U)
            sol=whole.solve(block,np.column_stack((b[m],F)),diag)
            x=sol[:,:nc];y=sol[:,nc:]
            bare_modes[m]=-(1+paired)*np.sum(b[-m]*x,axis=0)/(M*4*np.pi)
            u[m]=(4/M)*(V.T@(G.T@x))
            small=G.T@y
            if paired:
                u[-m]=(4/M)*(U.T@(y.T@b[-m]))
            else:
                sym.append(whole.relative(small,small.T))
                small=.5*(small+small.T)
            delta=(4/M)*((V.T@small)@U)
            S[m%4]-=delta
            if paired:S[(-m)%4]-=delta.T
            if m%8==0:print('mode',m,ranks[-1],'CPU',round(time.process_time()-t,1),flush=True)
            del block,F,G,U,V,sol,x,y,small,delta
    log('eliminated')
    v=a-u.reshape(M//4,4,n,nc).sum(0)
    sector=[];roots=[];direct=[]
    scatter=np.zeros((M,nc),complex)
    for j in range(4):
        sym.append(whole.relative(S[j],S[-j].T))
        y=whole.solve(S[j],v[j],diag)
        roots.append(y[root_ids])
        sector.append(-np.sum(v[-j]*y,axis=0)/(16*np.pi))
        direct.append(-np.sum(a[-j]*y,axis=0)/(16*np.pi))
        for m in range((-j)%4,M,4):
            scatter[m]=np.sum(u[m]*y,axis=0)/(16*np.pi)
    log('complete')
    bare=bare_modes.sum(0)
    amp=bare+np.sum(sector,axis=0)
    np.testing.assert_allclose(amp,bare+np.sum(direct,axis=0)+scatter.sum(0),atol=1.e-11,rtol=1.e-11)
    assert np.isfinite(amp).all() and np.max(diag,axis=0)[1]<1.e-7 and max(sym)<1.e-7
    tiled=lambda x:np.tile(x.reshape(18,3,2),(4,1,1))
    return dict(**meta,amp=tiled(amp),bare=tiled(bare),roots=np.array(roots),root_ids=root_ids,sector=np.array(sector),
        bare_modes=bare_modes.reshape(49,18,3,2),arm_terms=np.array(direct).reshape(4,18,3,2),
        wall_terms=scatter.reshape(M,18,3,2),diag=np.array(diag),symmetry=np.array(sym),stages=np.array(steps),
        ranks=np.array(ranks),disk_bytes=disk,exact=exact,rule=rule,drive_order=4,GHz=f,case='full',
        az=np.arange(0,360,5),el=el,cpu_s=steps[-1][0],wall_s=steps[-1][1],peak_MiB=whole.rss())

if __name__=='__main__':
    path,out,r,s,n,*args=sys.argv[1:]
    rule=tuple(map(int,args[:3])) if len(args)>=3 else (2,4,6)
    z=run(path,int(r),int(s),int(n),'compact' in args,rule,'exact' in args)
    np.savez_compressed(out,**z)
