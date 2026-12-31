"""Nested flux interpolation with no preferred diagonal."""
import time
import numpy as np
from scipy.sparse import coo_matrix,eye
from scipy.linalg import lu_solve

MODES={'Q':(), 'L':(0,), 'G':(1,2), 'D':(0,1,2), 'X':(0,1,2,3)}

def spaces(fine):
    # Include the old parent diagonal spaces on the finer grid. The
    # matching nine-cell controls have already been solved in Round 14.
    return MODES | {'T':(0,), 'F':(0,)} if fine else MODES

def coefficients(p):
    # Plane normal parallel to the shortest connector of opposite diagonals.
    # Project to that plane so both choices for the center represent one point.
    norm=lambda x:np.linalg.norm(x,axis=-1,keepdims=True)
    x=p[:,2]-p[:,0];y=p[:,3]-p[:,1]
    n=np.cross(x,y);n/=norm(n)
    R=np.stack([x,-y],axis=-1)
    A=R.transpose(0,2,1)
    u,v=np.linalg.solve(A@R,A@(p[:,1]-p[:,0])[:,:,None])[:,:,0].T
    w=.5*np.stack([1-u,1-v,u,v],axis=1)
    O=(w[:,:,None]*p).sum(1)
    basis=np.stack([x/norm(x),np.cross(n,x/norm(x))],axis=-1)
    q=(p-O[:,None])@basis
    r=np.roll(q,-1,axis=1)
    frac=q[:,:,0]*r[:,:,1]-q[:,:,1]*r[:,:,0]
    assert np.min(frac)>0 and np.min(w)>0
    frac/=frac.sum(1,keepdims=True)

    # Matrix H maps outward boundary fluxes to the four radial fluxes.
    # Remove a radial dilation, integrate the remaining boundary flux to
    # a stream function, and interpolate that scalar at the center.
    P=np.eye(4)-frac[:,:,None]
    phi=np.cumsum(P,axis=1)
    mid=(w[:,None,:]@np.roll(phi,1,axis=1))
    H=mid-phi
    # An interior circulation has equal outward flux at the second ray
    # of every child. Two independent slopes add zero-mean linear charge.
    centroid=(q+r)/3
    slopes=frac[:,:,None]*(centroid-frac[:,None,:]@centroid)
    rays=np.cumsum(slopes,axis=1)
    rays-=rays.mean(1,keepdims=True)
    gradients,Q=np.linalg.qr(rays)
    assert np.min(abs(Q[:,[0,1],[0,1]]))>1.e-8
    W=np.concatenate([np.full((len(p),4,1),.5),gradients],axis=2)
    return H,W,q,frac,w

def prolongation(edges,N,mask,H,W,kind):
    # Signed local edges are opposite the corresponding local vertices.
    e=edges[mask].reshape(-1,4,3)
    np.testing.assert_array_equal(e[:,:,0],-np.roll(e[:,:,1],-1,axis=1))
    ext=e[:,:,2];rad=e[:,:,0]
    inner=np.abs(rad).ravel()-1
    assert len(np.unique(inner))==len(inner)
    keep=np.ones(N,bool)
    keep[inner]=False
    assert keep[np.abs(ext)-1].all()
    outer=np.flatnonzero(keep)
    rows=[outer];cols=[outer];values=[np.ones(len(outer))]
    def put(src,coef):
        r=np.broadcast_to(rad[:,:,None],coef.shape)
        c=np.broadcast_to(src[:,None,:],coef.shape)
        rows.append(abs(r).ravel()-1);cols.append(abs(c).ravel()-1)
        values.append((np.sign(r)*np.sign(c)*coef).ravel())
    put(ext,H)
    if MODES[kind]:
        sel=list(MODES[kind])
        keep[abs(rad[:,sel])-1]=True
        put(rad[:,sel],W[:,:,sel])
    P=coo_matrix((np.hstack(values),(np.hstack(rows),np.hstack(cols))),shape=(N,N)).tocsr()
    # Check orientation and assembly using random complex currents.
    rng=np.random.default_rng(20261114)
    t=rng.normal(size=N)+1j*rng.normal(size=N)
    y=P@t
    np.testing.assert_array_equal(y[outer],t[outer])
    g=t[abs(ext)-1]*np.sign(ext)
    l=t[abs(rad)-1]*np.sign(rad)
    pred=(H@g[:,:,None])[:,:,0]
    if MODES[kind]:
        pred+=(W[:,:,sel]@l[:,sel,None])[:,:,0]
    np.testing.assert_allclose(pred,y[abs(rad)-1]*np.sign(rad),atol=1.e-12)
    return P,keep

def projection(ed,N,U,split,H,W,kind):
    if kind in ('T','F'):
        from restrict import restriction
        return restriction(ed,N,U,split.mask,split.ratio,'TF'.index(kind))
    if kind=='X':return [eye(N//4,format='csr',dtype=complex)]*4,0.
    p,keep=prolongation(ed,N,split.mask,H,W,kind)
    mats=[];err=0.
    for V in U:
        groups=np.bincount(V.indices,weights=keep)
        assert np.all((groups==0)|(groups==4))
        R=p@V[:,groups>0]
        A=(V.conj().T@R).tocsr()
        diff=V@A-R
        err=max(err,np.max(abs(diff.data),initial=0.))
        mats.append(A)
    assert err<1.e-10,err
    return mats,err

def solve(t,ed,N,U,split,bands,drives,fixed,root,xyz,log):
    from cross import ds
    z=dict(root_xyz=xyz,sides=split.sides,points=split.points,ratio=split.ratio,
           n_tri=len(t),n_edges=N)
    H,W,*_=coefficients(split.sides)
    z.update(H=H,W=W)
    for kind in spaces(len(split.sides)==2232):
        start=time.process_time()
        Q,dev=projection(ed,N,U,split,H,W,kind)
        J=0
        amp=np.broadcast_to(fixed,(18,3,2)).copy()
        err=cond=projected=rich=0.
        for m,(B,D) in enumerate(zip(bands,drives)):
            L=Q[m].conj().T
            A=(L@(Q[m].T@B.T).T) if kind!='X' else B
            V=L@D
            lu,ck=ds.s.factor(A)
            y=lu_solve(lu,V)
            cond=max(cond,ck)
            err=max(err,np.linalg.norm(A@y-V)/np.linalg.norm(V))
            I=Q[m]@y
            residual=B@I-D
            projected=max(projected,np.linalg.norm(L@residual)/np.linalg.norm(V))
            rich=max(rich,np.linalg.norm(residual)/np.linalg.norm(D))
            J+=U[m][abs(root)-1]@I
            amp-=np.sum(drives[-m]*I,axis=0).reshape(amp.shape)/(4*np.pi)
            del lu,I,A
        assert max(err,projected)<1.e-8 and np.isfinite(amp).all()
        coeff=(np.sign(root)[:,None]*J).reshape(len(root),18,3,2)
        for k,v in dict(amp=np.tile(amp,(4,1,1)),root=coeff,
             residual=err,cond=cond,projected=projected,rich=rich,dof=4*Q[0].shape[1],commute=dev,
             extra_cpu=time.process_time()-start).items():
            z[kind+'_'+k]=v
        log('space',kind,z[kind+'_dof'],err,dev)
    return z
