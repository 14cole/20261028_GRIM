"""Independent endpoint and representative-row checks on the projected block update."""
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix,coo_matrix
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
R16=HERE.parents[1]/'PO_REVIEW_16'
N=19752
M=N//4
ROT=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])

def layout(case,t):
    with np.load(R16/'R5'/(case+'.npz')) as z:
        ed=z['ed']
        signroot=z['root']
        xyz=z['root_xyz']
        fin=z['mask']
        sides=z['sides']
        p=np.broadcast_to(z['points'][0,:,None,:],sides.shape)
        expected=np.stack([sides,np.roll(sides,-1,axis=1),p],axis=2).reshape(-1,3,3)
        np.testing.assert_array_equal(t[fin],expected)
    assert t.shape==(13104,3,3) and ed.shape==(len(t),3)
    np.testing.assert_array_equal(fin,np.arange(len(t))>=4176)
    # Rebuild the directed edge table from each triangle's winding.
    lines=np.stack([np.roll(t,-1,1),np.roll(t,1,1)],axis=2)
    e=abs(ed)-1
    np.testing.assert_array_equal(np.bincount(e.ravel()),[2]*19560+[1]*192)
    np.testing.assert_array_equal(np.bincount(e.ravel(),weights=np.sign(ed.ravel())),[0]*19560+[1]*192)
    directed=np.empty((N,2,3))
    directed[e]=np.where(ed[:,:,None,None]>0,lines,lines[:,:,::-1])
    np.testing.assert_array_equal(directed[e],np.where(ed[:,:,None,None]>0,lines,lines[:,:,::-1]))
    # All 168 junctions use exactly the orientation of the incident fin.
    v=np.zeros(N,int)
    np.add.at(v,e[fin],np.sign(ed[fin]))
    root=np.flatnonzero(v)
    assert len(root)==168 and np.all(abs(v[root])==1)
    np.testing.assert_array_equal((root+1)*v[root],signroot)
    dist=np.minimum(np.linalg.norm(directed[root]-xyz,axis=(1,2)),
                    np.linalg.norm(directed[root,::-1]-xyz,axis=(1,2)))
    assert dist.max()<2.e-11
    z=directed[root,:,-1]
    r=np.linalg.norm(directed[root,:,:2],axis=2)
    np.testing.assert_allclose(r,.1016*(5+z/.254)/6,atol=1.e-12,rtol=0)
    np.testing.assert_allclose([z.min(),z.max()],[.0508,.2032],atol=1.e-12,rtol=0)
    return ed,directed,root

def transform(case,directed):
    # This test matches two oriented endpoints simultaneously, without
    # consulting triangle centroids, adjacent faces or a sector transform.
    twins=np.concatenate([directed,directed[:,::-1]])
    d,j=cKDTree(twins.reshape(2*N,6)).query((directed@ROT).reshape(N,6),k=2)
    assert d[:,0].max()<2.e-11 and d[:,1].min()>1.e-5
    turn=j[:,0]%N
    sgn=np.where(j[:,0]<N,1,-1)
    np.testing.assert_array_equal(np.sort(turn),np.arange(N))
    group=np.arange(N)
    for _ in range(3):group=np.minimum(group,group[turn])
    first=np.unique(group)
    assert len(first)==M
    order=np.empty((4,M),int)
    sign=np.empty_like(order)
    x=first
    w=np.ones(M,int)
    for step in range(4):
        order[step]=x
        sign[step]=w
        w=w*sgn[x]
        x=turn[x]
    np.testing.assert_array_equal(x,first)
    assert np.all(w==1)
    np.testing.assert_array_equal(np.sort(order.ravel()),np.arange(N))
    # Compare the independent result to the actual Round 16 band generator.
    U=[]
    with np.load(HERE/case/'sectors.npz') as z:
        vals,cols=z['values'],z['columns']
    for j in range(4):
        values=sign*.5*(1j**j)**np.arange(4)[:,None]
        columns=np.tile(np.arange(M),4)
        H=csr_matrix((values.ravel(),(order.ravel(),columns)),shape=(N,M))
        np.testing.assert_array_equal(H.data,vals[j])
        np.testing.assert_array_equal(H.indices,cols[j])
        U.append(H)
    return U,order,sign,d[:,0].max()

def relative_sparse(x,y):
    return np.linalg.norm((x-y).data)/np.linalg.norm(y.data)

def project(case,rule,ed,root,maps,diag,pairs,both):
    U,order,sign,coord=maps
    ids=abs(ed)-1
    dirs=np.sign(ed)
    def scatter(i,j,data):
        r,c=np.broadcast_arrays(ids[i,:,None],ids[j,None,:])
        vals=data*dirs[i,:,None]*dirs[j,None,:]
        return coo_matrix((vals.ravel(),(r.ravel(),c.ravel())),shape=(N,N)).tocsr()
    a=np.arange(len(ids))
    i,j=pairs.T
    sd=scatter(a,a,diag)
    off=scatter(i,j,both)
    D=sd+off+off.T
    norm=np.linalg.norm(D.data)
    assert norm>0
    assert relative_sparse(D,D.T)<1.e-9
    # Matrix-free cross-check. The three complex test vectors
    # preserve the distinction between transpose and Hermitian transpose.
    rng=np.random.default_rng(1702)
    X=rng.standard_normal((N,3))+1j*rng.standard_normal((N,3))
    C=dirs[:,:,None]*X[ids]
    B=diag@C
    np.add.at(B,i,both@C[j])
    np.add.at(B,j,both.transpose(0,2,1)@C[i])
    action=np.zeros_like(X)
    np.add.at(action,ids,B*dirs[:,:,None])
    factor=np.linalg.norm(action-D@X)/np.linalg.norm(action)
    assert factor<1.e-12
    # Independent reduction route. The first row of each four-edge orbit
    # suffices if the update commutes with cyclic shifts. Fold its four
    # blocks against sector phase and rotate the resulting action back.
    first=order[0]
    rows=D[first]
    parts=[rows[:,k].multiply(s).tocsr() for k,s in zip(order,sign)]
    folded=[]
    projected=[]
    summed=np.zeros_like(X)
    for h,H in enumerate(U):
        J=(H.conj().T@(D@H)).tocsr()
        projected.append(J)
        F=sum((1j**h)**n*part for n,part in enumerate(parts))
        folded.append(F)
        summed+=H@(F@(H.conj().T@X))
    discrepancy=np.linalg.norm(action-summed)/np.linalg.norm(action)
    root_gap=np.linalg.norm((action-summed)[root])/np.linalg.norm(action[root])
    full_share=np.linalg.norm(D[root].data)**2/norm**2
    diag_abs=np.linalg.norm(sd.data)
    extra_abs=np.linalg.norm((off+off.T).data)
    result=[]
    for h,H in enumerate(U):
        J=projected[h]
        cyclic=relative_sparse(H@J,D@H)
        reciprocal=relative_sparse(J,projected[-h].T)
        difference=relative_sparse(folded[h],J)
        assert max(discrepancy,root_gap,cyclic,difference)<1.e-7
        assert reciprocal<1.e-9
        result.append(dict(case=case,rule=rule,sector=h,nnz=J.nnz,
            coordinate_m=coord,direct_action_rel=factor,representative_rel=difference,
            cyclic_rel=cyclic,transpose_rel=reciprocal,all_rows_rel=discrepancy,root_rows_rel=root_gap,
            total_fro=norm,self_fro=diag_abs,both_orders_fro=extra_abs,root_row_fraction=full_share,
            sector_fro=np.linalg.norm(J.data)))
    return result
