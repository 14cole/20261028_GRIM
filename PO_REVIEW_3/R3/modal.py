"""Discrete cyclic inverse and local correction on the fixed laboratory controls."""
from controls import (AZ,EL,FREQ,CONTROLS,MESH,Path,BASE,np,load,make,tempfile,put)
import ctypes as ct
import resource
import subprocess
from time import perf_counter
from scipy.linalg import lu_factor,lu_solve,get_lapack_funcs


def adapter(folder,f4):
    # Preserve the F4 integrals and pack just the changed rows [C.T, D].
    source=(folder/"part.cpp").read_text()
    original="Z[u*ne+v]+=z;if(i!=j)Z[v*ne+u]+=z;"
    assert source.count(original)==1
    source=source.replace(original,"""
   if(u>=shared)Z[(u-shared)*ne+v]+=z;
   if(i!=j && v>=shared)Z[(v-shared)*ne+u]+=z;""")
    (folder/"packed.cpp").write_text(source)
    subprocess.run(["g++","-O3","-std=c++17","-shared","-fPIC","packed.cpp","-o","packed.so"],
                   cwd=folder,check=True)
    packed=ct.CDLL(str(folder/"packed.so")).part
    packed.argtypes=f4.part.argtypes
    packed.restype=None
    return packed


def support(t,ed,N):
    # Numerical identity rule from F4. A seam function has only one preserved half.
    keys=[[] for _ in range(N)]
    for face,edges in zip(t,ed):
        stamp=face.tobytes()
        for j,edge in enumerate(edges):
            keys[abs(edge)-1].append((int(np.sign(edge)),j,stamp))
    assert all(len(k)==2 for k in keys)
    table={tuple(sorted(k)):i for i,k in enumerate(keys)}
    assert len(table)==N
    return table


def permutation(t,ed,N,sectors):
    # The generation order is identical in each rotated sector. Track signed RWG flux.
    step=2*np.pi/sectors
    rot=np.array([[1.,0.,0.],[0.,np.cos(step),np.sin(step)],[0.,-np.sin(step),np.cos(step)]])
    np.testing.assert_allclose(t@rot,np.roll(t,-len(t)//sectors,axis=0),rtol=0,atol=3e-14)
    nxt=np.roll(ed,-len(t)//sectors,axis=0)
    mapping=np.zeros(N,dtype=np.int32)
    mapping[abs(ed)-1]=nxt*np.sign(ed)
    np.testing.assert_array_equal(mapping[abs(ed)-1]*np.sign(ed),nxt)
    per=N//sectors
    perm=np.zeros(N,dtype=np.int32)
    j=0
    for edge in range(N):
        if perm[edge]:
            continue
        i,sign=edge,1
        for m in range(sectors):
            assert perm[i]==0
            perm[i]=sign*(m*per+j+1)
            k=mapping[i]
            sign*=int(np.sign(k))
            i=abs(k)-1
        assert i==edge and sign==1
        j+=1
    assert j==per
    index=np.argsort(abs(perm)).reshape(sectors,per)
    signs=np.sign(perm[index])
    return perm,index,signs


def rhs(f4,t,ed,N,k):
    looks,v,h=f4.grid(AZ,EL)
    b=np.zeros((N,2,len(looks)),complex)
    for a,c,d,w in f4.q7:
        pos=t[:,0]*a+t[:,1]*c+t[:,2]*d
        phase=np.exp(1j*k*(pos@looks.T))*(w*.5)
        for j in range(3):
            for pol,basis in enumerate([v,h]):
                np.add.at(b[:,pol],abs(ed[:,j])-1,((pos-t[:,j])@basis.T)*phase*np.sign(ed[:,j,None]))
    return b.reshape(N,-1)


def factor(A):
    lu,piv=lu_factor(A,check_finite=True)
    rcond,info=get_lapack_funcs("gecon",(lu,))(lu,np.linalg.norm(A,1))
    assert info==0 and rcond>0
    return (lu,piv),1/rcond


def assembly(f4,fw,packed,name,n,f):
    nr=CONTROLS[name][0]
    bare,olded,N=fw.mesh(make(name,n,False))
    changed,newed,M=fw.mesh(make(name,n))
    before=support(bare,olded,N)
    after=support(changed,newed,M)
    same=[s for s in before if s in after]
    K=len(same)
    L=N-K
    P=M-K
    keep=np.array([before[s] for s in same])
    removed=np.setdiff1d(np.arange(N),keep)
    retained=np.array([after[s] for s in same])
    order=np.r_[retained,np.setdiff1d(np.arange(M),retained)]
    newed=np.ascontiguousarray((np.argsort(order)[abs(newed)-1]+1)*np.sign(newed),dtype=np.int32)
    old_faces={face.tobytes() for face in bare}
    cross=sum(sum(x[2] in old_faces for x in s)==1 for s in after)
    assert cross==sum(2*(1+count)*n for _,_,count,_,_ in CONTROLS[name][3])
    perm,index,sign=permutation(bare,olded,N,nr)
    k=2*np.pi*f/.299792458
    hi=fw.quad(8)
    args=(fw.q3.ctypes.data,len(fw.q3),fw.q7.ctypes.data,len(fw.q7),hi.ctypes.data,len(hi),k)
    nb=N//nr
    row=np.zeros((nb,nr,nb),complex)
    fw.orbit(bare.ctypes.data,len(bare),N,olded.ctypes.data,*args,
             row.ctypes.data,perm.ctypes.data,nb)
    change=np.zeros((P,M),complex)
    packed(changed.ctypes.data,len(changed),M,newed.ctypes.data,*args,change.ctypes.data,K)
    C,D=change[:,:K].T,change[:,K:]
    np.testing.assert_allclose(D,D.T,rtol=1e-12,atol=1e-14)
    B=rhs(f4,changed,newed,M,k)
    diag=dict(shape=name,n=n,GHz=f,sectors=nr,body_edges=N,total_edges=M,
              unchanged=K,removed=L,local=P,seam=cross,block=nb)
    return diag,keep,removed,index,sign,row,C,D,B


def spectral(index,sign,row,keep,removed,C,B):
    nr,nb=index.shape
    N=nr*nb
    # Zero-extended loads for unchanged supports, plus deleted support selectors.
    loads=np.zeros((N,B.shape[1]+C.shape[1]+len(removed)),complex)
    loads[keep,:B.shape[1]]=B[:len(keep)]
    loads[keep,B.shape[1]:-len(removed)]=C
    loads[removed,np.arange(-len(removed),0)]=1
    sol=np.fft.fft(loads[index]*sign[...,None],axis=0)
    del loads
    worst=0
    # First block row rather than column, hence the positive transform.
    blocks=np.fft.ifft(row,axis=1)*nr
    for j in range(nr):
        lu,cond=factor(blocks[:,j])
        worst=max(worst,cond)
        sol[j]=lu_solve(lu,sol[j],check_finite=False)
    assert np.isfinite(sol).all()
    return sol,worst


def recover(f4,sol,cap,index,sign,keep,removed,C,D,B,correct):
    K=len(keep)
    nr,nb=index.shape
    modes=np.arange(nr)
    kept=np.minimum(modes,nr-modes)<=cap
    projected=np.fft.ifft(sol*kept[:,None,None],axis=0)
    # Return to physical edge order including the flux sign.
    field=np.empty((nr*nb,sol.shape[-1]),complex)
    field[index]=sign[...,None]*projected
    del projected
    L=len(removed)
    X=field[keep,:-L]
    cond_L=None
    if correct:
        # The inverse of an open remainder is not the restricted closed inverse.
        ll,cond_L=factor(field[removed,-L:])
        X-=field[keep,-L:]@lu_solve(ll,field[removed,:-L],check_finite=False)
    del field
    Y,T=X[:,:B.shape[1]],X[:,B.shape[1]:]
    S=D-C.T@T
    schur,cond_S=factor(S)
    J=np.empty_like(B)
    J[K:]=lu_solve(schur,B[K:]-C.T@Y,check_finite=False)
    J[:K]=Y-T@J[K:]
    response=f4.bilinear(B,J).diagonal(axis1=1,axis2=2).reshape(len(AZ),len(EL),2)
    assert np.isfinite(response).all()
    return response,dict(retained=int(kept.sum()),cond_deleted=cond_L,cond_schur=cond_S)


def trial(f4,fw,packed,name,n,f):
    start=perf_counter()
    diag,keep,removed,index,sign,row,C,D,B=assembly(f4,fw,packed,name,n,f)
    assembled=perf_counter()
    sol,cond=spectral(index,sign,row,keep,removed,C,B)
    transformed=perf_counter()
    diag.update(max_cond_mode=cond,assembly_s=assembled-start,
                modes_s=transformed-assembled,peak_before_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    stats=[]
    fields={}
    cap=diag["sectors"]//2
    tests=[(cap,True),(cap,False)]+[(j,True) for j in range(2,cap)]
    for m,correct in tests:
        t=perf_counter()
        field,info=recover(f4,sol,m,index,sign,keep,removed,C,D,B,correct)
        elapsed=perf_counter()-t
        fields["corrected_"+str(m) if correct else "restricted"]=field
        stats.append(dict(**diag,corrected=int(correct),cap=m,**info,local_s=elapsed,
                          full_cost_s=transformed-start+elapsed,
                          process_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    return stats,fields


def run():
    stats=[]
    fields={}
    with tempfile.TemporaryDirectory() as folder:
        f4,fw=load(Path(folder))
        packed=adapter(Path(folder),f4)
        for n in MESH:
            for name in CONTROLS:
                for f in FREQ:
                    info,resp=trial(f4,fw,packed,name,n,f)
                    stats.extend(info)
                    fields.update({f"{name}_{n}_{f}_{key}":val for key,val in resp.items()})
                    print(name,n,f,round(info[0]["full_cost_s"],3),info[0]["process_peak_MiB"],flush=True)
                    put("systems.csv",stats)
                    np.savez_compressed(BASE/"modal_fields.npz",**fields)


if __name__=="__main__":
    run()
