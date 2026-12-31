"""Conservative restrictions for both coarse flux spaces on four child triangles."""
import numpy as np
from scipy.sparse import coo_matrix,eye
from scipy.linalg import lu_solve

def restriction(ed,N,U,mask,ratio,j):
    # Triangle k is (boundary k, boundary k+1, center).
    # Rotate indices by one step to make the F diagonal first.
    e=np.roll(ed[mask].reshape(-1,4,3),-j,axis=1)
    rat=ratio[j]
    np.testing.assert_array_equal(e[:,:,0],-np.roll(e[:,:,1],-1,axis=1))
    # Outer fluxes are unchanged. The signed index on the first
    # segment of each selected diagonal denotes its full parent flux.
    ext=e[:,:,2]
    diag=e[:,0,1]
    inner=np.abs(e[:,:,0]).ravel()-1
    assert len(np.unique(inner))==len(inner)
    kept=np.ones(N,bool)
    kept[inner]=False
    assert kept[np.abs(ext)-1].all()
    outer=np.flatnonzero(kept)
    kept[np.abs(diag)-1]=True
    cols=[outer]; rows=[outer]; vals=[np.ones(len(outer))]
    def put(target,src,w):
        cols.append(abs(src)-1)
        rows.append(abs(target)-1)
        vals.append(w*np.sign(src)*np.sign(target))
    for p,f,d in [(0,rat,diag),(2,1-rat,-diag)]:
        # Parent has exterior half fluxes a,b and diagonal d.
        # Child (A,B,O) has divergence integral f*(a+b+d).
        # Its exterior edge flux is a and its AO flux is f*d.
        put(e[:,p,1],d,f)
        put(e[:,p,0],ext[:,p+1],f)
        put(e[:,p,0],ext[:,p],f-1)
    P=coo_matrix((np.hstack(vals),(np.hstack(rows),np.hstack(cols))),shape=(N,N)).tocsr()
    # Independently verify each signed segment and the divergence shares.
    rng=np.random.default_rng(2026)
    x=rng.standard_normal(N)+1j*rng.standard_normal(N)
    y=P@x
    assert (y[outer]==x[outer]).all()
    z=y[abs(e)-1]*np.sign(e)
    parent=x[abs(diag)-1]*np.sign(diag)
    for p,f,d in [(0,rat,parent),(2,1-rat,-parent)]:
        np.testing.assert_allclose(z[:,p,1]+z[:,p+1,0],d,atol=1e-13)
        q=z[:,p,2]+z[:,p+1,2]+d
        np.testing.assert_allclose(z[:,p].sum(1),f*q,atol=1e-13)
        np.testing.assert_allclose(z[:,p+1].sum(1),(1-f)*q,atol=1e-13)
    if U is None:  # Unreduced map used by the independent point test.
        return P
    # P maps one orbit to the corresponding physical full-space vector.
    # Project it into the matching fine sector and verify commutation.
    out=[];err=0
    for H in U:
        by_sector=np.bincount(H.indices,weights=kept)
        assert np.all((by_sector==0)|(by_sector==4))
        R=P@H[:,by_sector>0]
        Q=(H.conj().T@R).tocsr()
        err=max(err,np.max(abs((H@Q-R).data),initial=0.))
        out.append(Q)
    assert err<1e-9
    return out,err

def solve(t,ed,N,U,split,bands,drives,fixed,root,xyz,log):
    from cross import ds
    z=dict(root_xyz=xyz,sides=split.sides,points=split.points,ratio=split.ratio,
           n_tri=len(t),n_edges=N)
    for j,side in enumerate('TFX'):
        if side=='X':
            Q=[eye(N//4,format='csr',dtype=complex)]*4
            dev=0.
        else:
            Q,dev=restriction(ed,N,U,split.mask,split.ratio,j)
        J=0
        amp=np.broadcast_to(fixed,(18,3,2)).copy()
        err=cond=projected=rich=0.
        for m,(B,D) in enumerate(zip(bands,drives)):
            L=Q[m].conj().T
            A=(L@(Q[m].T@B.T).T) if side!='X' else B
            V=L@D
            lu,ck=ds.s.factor(A)
            y=lu_solve(lu,V)
            cond=max(cond,ck)
            err=max(err,np.linalg.norm(A@y-V)/np.linalg.norm(V))
            I=Q[m]@y
            # Re-test with the full, unprojected equation. The restricted
            # solution must be stationary against its own subspace only.
            residual=B@I-D
            projected=max(projected,np.linalg.norm(L@residual)/np.linalg.norm(V))
            rich=max(rich,np.linalg.norm(residual)/np.linalg.norm(D))
            J+=U[m][abs(root)-1]@I
            amp-=np.sum(drives[-m]*I,axis=0).reshape(amp.shape)/(4*np.pi)
            del lu,I,A
        assert max(err,projected)<1.e-8 and np.isfinite(amp).all()
        coeff=(np.sign(root)[:,None]*J).reshape(len(root),18,3,2)
        for k,v in dict(amp=np.tile(amp,(4,1,1)),root=coeff,
             residual=err,cond=cond,projected=projected,rich=rich,dof=4*Q[0].shape[1],commute=dev).items():
            z[side+'_'+k]=v
        log('space',side,z[side+'_dof'],err,dev)
    return z
