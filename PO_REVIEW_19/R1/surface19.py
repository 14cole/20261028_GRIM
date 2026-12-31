"""Match the physical conductor by vertices independently of the reduced system."""
from design19 import *

def physical(v):
    wall,idx,arm,ie,touch,meta=v
    m,L=wall.shape[:2]
    n=int(meta['n'])
    t=m//96
    span=int(meta['span_cells'])
    assert m==M and t==2 and L==meta['intervals']
    centers=wall.mean(axis=2)
    dz=np.mod(np.rad2deg(np.arctan2(centers[:,:,1],centers[:,:,0]))-12.+45.,90.)-45.
    hole=(abs(dz)<1.875)&(centers[:,:,2]>.0508)&(centers[:,:,2]<.2032)
    assert hole.sum()==4*n*t
    low=np.flatnonzero(hole[0])[0]
    high=low+n
    killed=np.unique(abs(idx[hole]))
    assert len(killed)==4*(2*n*t+n+t)
    np.testing.assert_array_equal(killed,np.sort(np.concatenate([touch+1+j*m*(2*L-1)//4 for j in range(4)])))
    cut=np.isin(abs(idx),killed)
    old=np.where(cut,0,idx)
    wall_size=m*(2*L-1)
    K=abs(ie).max()
    F=2*(n+t)*span+n*t
    count=2*(n+t)
    assert F==meta['fin_panels_per_arm'] and len(arm)==F+count
    assert (ie[:F]!=0).all()
    assert np.all(np.count_nonzero(ie[F:],axis=1)==1)
    ids=np.sort(abs(ie[F:][ie[F:]!=0]))-1
    assert len(ids)==count
    faces=[wall[~hole]]
    labels=[]
    for j in range(4):
        sec=j*m//4
        q=mesh.rotate(arm,j)
        J=ie+np.sign(ie)*(wall_size+j*K)
        faces.append(q[:F])
        labels.append(J[:F])
        rr=np.r_[np.full(n,(sec-1)%m),np.full(n,sec+t),sec+np.arange(t),sec+np.arange(t)]
        ll=np.r_[low:high,low:high,np.full(t,low-1),np.full(t,high)]
        np.testing.assert_allclose(q[F:],wall[rr,ll],atol=2.e-15,rtol=0)
        np.testing.assert_array_equal(J[F:]!=0,cut[rr,ll])
        old[rr,ll]+=J[F:]
    q=np.concatenate(faces)
    signed=np.concatenate([old[~hole],*labels])
    dense,pairs,vertex_count=geometry.incidence(q)
    assert len(q)==meta['panels']
    assert len(pairs)==meta['unknowns']==2*len(q)-m
    assert np.count_nonzero(dense==0)==2*m
    assert np.array_equal(signed==0,dense==0)
    a,b=signed.ravel()[pairs].T
    np.testing.assert_array_equal(a,-b)
    assert len(np.unique(abs(a)))==len(pairs)
    roots=np.flatnonzero((pairs[:,0]<4*len(faces[0])) & (pairs[:,1]>=4*len(faces[0])))
    assert len(roots)==4*count==meta['root_edges']
    pos=roots[np.argsort(abs(a[roots]))]
    np.testing.assert_array_equal(abs(a[pos]),np.concatenate([ids+1+wall_size+j*K for j in range(4)]))
    mapped=(np.sign(a[pos])*(pos+1)).reshape(4,-1)
    assert np.sign(mapped).min()!=0
    return q,dense,ids,mapped,dict(vertices=vertex_count,physical_edges=len(pairs),holes=int(hole.sum()),
        trace_edges=len(pos),collapsed=2*m,covered_edges=len(killed),physical_panels=len(q),euler=vertex_count-len(pairs)+len(q))
