"""Reduce the band to two wing interiors and split direct and mediated blocks."""
import numpy as np
from scipy.linalg import lu_solve,lu_factor

def partition(t,ed,fins,N,root,L):
    xy=t[:,:,:2].mean(axis=1)
    a=np.rad2deg(np.arctan2(xy[:,1],xy[:,0]))
    groups=[]
    for center in [19.,158.]:
        sel=fins&(abs(a-center)<30.)
        hits=np.bincount(abs(ed[sel].ravel())-1,minlength=N)
        groups.append(hits)
    np.testing.assert_array_equal(sum(groups),np.bincount(abs(ed[fins].ravel())-1,minlength=N))
    assert not (groups[0]*groups[1]).any()
    np.testing.assert_array_equal(np.flatnonzero(sum(groups)==1),np.sort(abs(root)-1))
    u,v=[np.flatnonzero(g==2) for g in groups]
    return u,v,L[np.ix_(u,v)],L[np.ix_(v,u)],len(root)

def controls_at_cut(blocks,L,W,fixed,field,amp):
    u,v,uv,vu,r=blocks
    K=np.r_[u,v]
    H=np.setdiff1d(np.arange(len(W)),K)
    def solve(a,b):return lu_solve(lu_factor(a),b)
    q,t=np.split(solve(L[np.ix_(H,H)],np.column_stack((W[H],L[np.ix_(H,K)]))),[W.shape[1]],axis=1)
    B=L[np.ix_(K,H)]
    D=L[np.ix_(K,K)]
    C=D-B@t
    V=W[K]-B@q
    def receive(i):return fixed+field(W[K],i)+field(W[H],q-t@i)
    i=solve(C,V)
    x=np.empty_like(W)
    x[K]=i
    x[H]=q-t@i
    err=np.linalg.norm(L@x-W)/np.linalg.norm(W)
    assert err<1.e-9
    conn=receive(i)
    np.testing.assert_allclose(conn,amp,atol=5.e-11,rtol=1.e-9)
    k=len(u)
    apart=np.vstack([solve(C[:k,:k],V[:k]),solve(C[k:,k:],V[k:])])
    C[:k,k:]-=uv
    C[k:,:k]-=vu
    return dict(connected=conn, no_direct=receive(solve(C,V)), no_mutual=receive(apart),
                uncoupled=fixed+field(W[H],q)+field(W[K],solve(D,W[K])),
                wing1=k,wing2=len(v),wall=len(H),root_count=r,error=err)
