"""Compare a four-sector correction with physical tall systems on a small mesh."""
from pathlib import Path
import resource,sys,time
import numpy as np
from scipy.linalg import lu_factor,lu_solve,qr,solve_triangular,lstsq
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from stress import norm,rel,tall
from reduced import residuals

P=Path(__file__).resolve().parent
R15=P.parents[1]/'PO_REVIEW_15/R2'
sys.path.insert(0,str(R15))
from interior import vehicle,geometry,scale,kernel,locations,orbit,whole,mesh,VARIANTS

def timer():
    return np.array([time.process_time(),time.perf_counter(),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])

def cost(t):
    return timer()-t*[1,1,0]

def field(B,X):
    return -np.sum(B*X,axis=0)/(4*np.pi)

def symmetry(q,edges):
    """Derive the signed permutation from rotated panels and local edge order."""
    center=q.mean(axis=1)
    dist,per=cKDTree(center).query(mesh.rotate(center,1))
    assert len(set(per))==len(q) and dist.max()<1.e-12
    np.testing.assert_allclose(q[per],mesh.rotate(q,1),atol=1.e-14,rtol=0)
    N=abs(edges).max()
    nxt=np.zeros(N+1,int)
    nxt[abs(edges)]=edges[per]*np.sign(edges)
    assert np.array_equal(nxt[abs(edges)],edges[per]*np.sign(edges))
    assert len(np.unique(abs(nxt)))==N+1
    ids=[];seen=set()
    for i in range(1,N+1):
        if i in seen: continue
        a=i
        for j in range(4):
            assert abs(a) not in seen
            seen.add(abs(a))
            ids.append(a)
            a=int(np.sign(a))*nxt[abs(a)]
        assert a==i
    ids=np.asarray(ids)
    assert len(ids)==N
    j=np.arange(N)
    U=[csr_matrix((.5*np.sign(ids)*(1j**s)**(j%4),(abs(ids)-1,j//4)),shape=(N,N//4))
       for s in range(4)]
    return U,abs(ids[::4])-1

def physical(work):
    start=timer()
    whole.library(work/'enhanced')
    q,edges,_,root,_=geometry.physical(vehicle('compact'))
    assert (len(q),abs(edges).max(),root.shape)==(624,1152,(4,6))
    k=2*np.pi*10000/299.792458
    rays,pol=whole.looks(np.arange(0,90,5),np.array([-60,0,60]))
    loc,nfit=locations('compact')
    assert (len(loc),nfit)==(10,8)
    Z=whole.matrix(q,edges,q,edges,k,(2,4,6))
    D=scale(q,edges)
    assert D.min()>0.
    B=whole.drive(q,edges,rays,pol,k)
    g,axes=orbit(loc,rays,pol,k)
    L=kernel(work,q,edges,k,np.vstack([mesh.rotate(loc,j) for j in range(4)]))
    H=-(axes[:,None]@L.reshape(4,len(loc),3,len(Z))).reshape(4,3*len(loc),len(Z))
    # Enforce the complete equations for every flux touching a flat end cap.
    caps=np.ptp(q[:,:,2],axis=1)<1.e-13
    assert caps.sum()==2*96 and np.all(np.isin(q[caps,0,2],[0.,.254]))
    mask=np.zeros(len(Z)+1,bool)
    mask[abs(edges[caps])]=True
    end=mask[1:]
    U,rep=symmetry(q,edges)
    return (Z,D,B,H,g,end,root,U,rep),cost(start)

def direct(data,locked):
    """Physical-space reference. No sectors or impedance inverse."""
    start=timer()
    Z,D,B,H,g,end,root,U,rep=data
    a=Z/D[:,None];b=B/D[:,None]
    if locked:
        ne=int(end.sum())
        Q,R=qr(a[end].conj().T,mode='full')
        x0=Q[:,:ne]@solve_triangular(R[:ne],b[end],trans=2)
        null=Q[:,ne:]
        assert norm(a[end]@null)/norm(a[end])<2.e-14
        assert rel(a[end]@x0,b[end])<1.e-12
        A=a[~end]@null
        d=b[~end]-a[~end]@x0
    else:
        A,d=a,b
    solutions=[]
    for width,w in VARIANTS:
        cut=int(24*width)
        h=H[:,:cut].reshape(4*cut,len(Z))
        v=g[:,:cut].reshape(4*cut,B.shape[1])
        if locked:
            v=v+h@x0
            h=h@null
        T=np.vstack([A,w*h])
        rhs=np.vstack([d,-w*v])
        x=tall(T,rhs)
        if w==1 and width==1:
            sv,_,rank,s=lstsq(T,rhs,lapack_driver='gelsd')
            svtest=[rel(sv,x),s[0]/s[-1]]
            assert rank==len(x) and svtest[0]<1.e-11
        solutions.append(x if not locked else x0+null@x)
    return np.stack(solutions),svtest,cost(start)

def sectors(data,locked):
    """Transform currents unitarily. Use one interior test per orbit."""
    start=timer()
    Z,D,B,H,g,end,root,U,rep=data
    Ds=D[rep]
    end=end if locked else end&False
    eq=end[rep];var=~eq
    W=np.fft.fft(g,axis=0)/4
    reduced=[]
    checks=[]
    for j,T in enumerate(U):
        cZ=Z@T
        A=T.conj().T@cZ
        b=T.conj().T@B
        h=H[0]@T
        assert rel(T@A,cZ)<1.e-11
        assert norm(D[:,None]*T.toarray()-T.toarray()*Ds[None,:])<1.e-13
        assert np.all(end[np.argsort(T.indices)]==eq.repeat(4))
        assert max(rel(H[i]@T,h*(1j**(j*i))) for i in range(4))<1.e-11
        if locked:
            p=lu_factor(A[np.ix_(eq,eq)])
            z=lu_solve(p,b[eq])
            K=lu_solve(p,A[np.ix_(eq,var)])
            G=A[np.ix_(var,eq)]
            v=b[var]-G@z
            a=A[np.ix_(var,var)]-G@K
            L=h[:,var]-h[:,eq]@K
            e=W[j]+h[:,eq]@z
        else:
            z=np.empty((0,B.shape[1]),complex)
            K=np.empty((0,len(A)),complex)
            v,a,L,e=b,A,h,W[j]
        fact=lu_factor(a)
        u,r,s=residuals(fact,L[:24],Ds[var],v,e[:24],[.1,1.,10.,.5])
        uh,rh,sh=residuals(fact,L[:12],Ds[var],v,e[:12],[1.])
        assert rel(uh,u)<1.e-13
        # Sign perturbation reverses only the effective interior forcing.
        # The second control drops the fixed contribution of eliminated fluxes.
        wrong=[residuals(fact,L[:24],Ds[var],v,rhs[:24],[1.])[1][1.]
               for rhs in [-e,W[j]]]
        states=[];interior=[]
        # The extra weight of 0.5 is the unit trial without the factor two.
        for width,w in [*VARIANTS,(1.,.5)]:
            if w:
                target=r[w] if width==1 else rh[w]
                x=lu_solve(fact,v+Ds[var,None]*target)
                rr=(a@x-v)/Ds[var,None]
                cut=int(24*width)
                grad=a.conj().T@(rr/Ds[var,None])+(2*w)**2*(L[:cut].conj().T@(L[:cut]@x+e[:cut]))
                scale0=a.conj().T@(v/Ds[var,None]**2)-(2*w)**2*(L[:cut].conj().T@e[:cut])
                checks.append([rel(rr,target),norm(grad)/norm(scale0)])
            else:
                x=u
            y=np.empty_like(b)
            y[var]=x
            y[eq]=z-K@x
            states.append(y)
            interior.append(e+L@x)
        for target in wrong:
            x=lu_solve(fact,v+Ds[var,None]*target)
            y=np.empty_like(b)
            y[var]=x
            y[eq]=z-K@x
            states.append(y)
            interior.append(e+L@x)
        reduced.append((np.asarray(states),np.asarray(interior),b,z,v))
    fields=np.zeros((8,B.shape[1]),complex)
    bad=np.zeros_like(fields)
    same=np.zeros_like(fields)
    X=np.zeros((8,*B.shape),complex)
    for j,(states,E,b,z,v) in enumerate(reduced):
        c,base,d=reduced[-j][2:]
        for k,x in enumerate(states):
            fields[k]+=field(c[eq],z)+field(d,x[var])
            bad[k]+=field(b.conj(),x)
            same[k]+=field(b,x)
            X[k]+=U[j]@x
    # Positive spatial expansion from Fourier coefficients of physical fields.
    energy=np.fft.ifft(np.stack([s[1] for s in reduced],axis=1),axis=1)*4
    return X,fields,energy,bad[2],same[2],np.max(checks,axis=0),cost(start)

def run(work):
    data,build=physical(work)
    Z,D,B,H,g,end,root,U,rep=data
    results=dict(assembly=build,length=D,caps=end)
    print('Assembly',build,'cap edges',end.sum(),flush=True)
    for locked,name in [(False,'all'),(True,'caps')]:
        X,sv,td=direct(data,locked)
        print('Direct',name,td,sv,flush=True)
        Y,F,E,bad,same,checks,ts=sectors(data,locked)
        print('Sector',name,ts,checks,flush=True)
        A=np.stack([field(B,x) for x in X])
        test=np.stack([field(B,x) for x in Y])
        e=np.stack([g+H@x for x in X])
        et=np.stack([g+H@x for x in Y])
        print('Errors',rel(Y[:5],X),rel(F[:5],A),rel(F,test),rel(E,et),rel(E[:5],e),flush=True)
        def summary(x):
            return np.array([norm(y) for y in x])
        def residual(x):
            return (Z@x-B)/D[:,None]
        def roots(x):
            return x[:,abs(root)-1]*np.sign(root)[None,:,:,None]
        out=dict(direct=A,reduced=F,check=test,direct_E=e,reduced_E=E[:5],
            direct_root=roots(X),reduced_root=roots(Y[:5]),bad=bad,same=same,
            energy=np.stack([np.sum(abs(residual(x))**2,axis=0) for x in X]),
            energy2=np.stack([np.sum(abs(residual(x))**2,axis=0) for x in Y]),
            hard=np.array([rel(Z[end]@x,B[end]) for x in Y]),
            current=summary(Y[:5]-X)/summary(X),reciprocity=rel(F,test),fold=rel(E,et),
            stationarity=checks,sv=sv,direct_time=td,sector_time=ts)
        results.update({name+'_'+k:v for k,v in out.items()})
    np.savez_compressed(P/'compact.npz',**results)

if __name__=='__main__':
    run(Path(sys.argv[1]))
