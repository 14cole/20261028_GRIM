"""Recover the physical surface by matching vertex pairs, before any field solve."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import mesh

def incidence(q):
    """Provide one independently numbered, signed flux per physical edge."""
    xyz,inv=np.unique(np.round(q.reshape(-1,3),10),axis=0,return_inverse=True)
    v=inv.ravel().reshape(-1,4)
    l=v[:,[0,1,0,3]]
    r=v[:,[3,2,1,2]]
    live=np.flatnonzero(l!=r)
    key=(np.minimum(l,r)*len(xyz)+np.maximum(l,r)).ravel()[live]
    order=np.argsort(key,kind='stable')
    assert len(order)%2==0
    pairs=live[order].reshape(-1,2)
    np.testing.assert_array_equal(key[order[::2]],key[order[1::2]])
    assert np.all(np.diff(key[order[::2]])>0)
    assert (pairs[:,0]//4!=pairs[:,1]//4).all()
    assert len(xyz)-len(pairs)+len(q)==2
    labels=np.zeros((len(q),4),np.int32)
    i=np.arange(1,len(pairs)+1)
    labels.flat[pairs[:,0]]=i
    labels.flat[pairs[:,1]]=-i
    return labels,pairs,len(xyz)

def physical(model):
    """Remove all four footprints geometrically. Check the algebraic constraints."""
    wall,idx,arm,ie,touch,meta=model
    M,L=wall.shape[:2]
    n=int(meta['n'])
    span=int(meta['span_cells'])
    assert M==96 and L==meta['intervals']
    centers=wall.mean(axis=2)
    dz=np.mod(np.rad2deg(np.arctan2(centers[:,:,1],centers[:,:,0]))-12.+45.,90.)-45.
    hole=(abs(dz)<.1)&(centers[:,:,2]>.0508)&(centers[:,:,2]<.2032)
    assert hole.sum()==4*n
    low=np.flatnonzero(hole[0])[0]
    high=low+n
    killed=np.unique(abs(idx[hole]))
    assert len(killed)==4*(3*n+1)
    np.testing.assert_array_equal(killed,np.sort(np.concatenate([touch+1+j*M*(2*L-1)//4 for j in range(4)])))
    cut=np.isin(abs(idx),killed)
    old=np.where(cut,0,idx)
    N=M*(2*L-1)
    K=abs(ie).max()
    F=2*(n+1)*span+n
    trace_len=2*(n+1)
    assert F==meta['fin_panels_per_arm'] and len(arm)==F+trace_len
    assert (ie[:F]!=0).all()
    assert np.all(np.count_nonzero(ie[F:],axis=1)==1)
    ids=np.sort(abs(ie[F:][ie[F:]!=0]))-1
    assert len(ids)==trace_len
    faces=[wall[~hole]]
    labels=[]
    for j in range(4):
        sec=j*M//4
        q=mesh.rotate(arm,j)
        J=ie+np.sign(ie)*(N+j*K)
        faces.append(q[:F])
        labels.append(J[:F])
        # Put the trace half on its actual neighbor, no duplicated wall faces.
        rr=np.r_[np.full(n,(sec-1)%M),np.full(n,(sec+1)%M),sec,sec]
        ll=np.r_[low:high,low:high,low-1,high]
        np.testing.assert_allclose(q[F:],wall[rr,ll],atol=2.e-15,rtol=0)
        np.testing.assert_array_equal(J[F:]!=0,cut[rr,ll])
        old[rr,ll]+=J[F:]
    q=np.concatenate(faces)
    signed=np.concatenate([old[~hole],*labels])
    dense,pairs,vertex_count=incidence(q)
    assert len(q)==meta['panels']
    assert len(pairs)==meta['unknowns']==2*len(q)-M
    assert np.count_nonzero(dense==0)==2*M
    assert np.array_equal(signed==0,dense==0)
    a,b=signed.ravel()[pairs].T
    np.testing.assert_array_equal(a,-b)
    assert len(np.unique(abs(a)))==len(pairs)
    # The wall precedes the four arms. For a root the first side is on the wall.
    roots=np.flatnonzero((pairs[:,0]<4*len(faces[0])) & (pairs[:,1]>=4*len(faces[0])))
    assert len(roots)==4*trace_len==meta['root_edges']
    pos=roots[np.argsort(abs(a[roots]))]
    np.testing.assert_array_equal(abs(a[pos]),np.concatenate([ids+1+N+j*K for j in range(4)]))
    mapped=(np.sign(a[pos])*(pos+1)).reshape(4,-1)
    assert np.sign(mapped).min()!=0
    return q,dense,ids,mapped,dict(vertices=vertex_count,physical_edges=len(pairs),holes=int(hole.sum()),
        trace_edges=len(pos),collapsed=2*M,covered_edges=len(killed),physical_panels=len(q),euler=vertex_count-len(pairs)+len(q))

def inspect(model):
    """Compare against the original aft section and independent stock profile."""
    w,i,a,j,t,m=model
    r,s=int(m['n']),int(m['span_cells'])
    base=mesh.make(r,96,compact=m['intervals']==6,radial=s)
    np.testing.assert_array_equal(a,base[2])
    np.testing.assert_array_equal(j,base[3])
    aft=np.count_nonzero(base[0][0,:,2,2]<=.254)
    np.testing.assert_array_equal(w[:,:aft],base[0][:,:aft])
    q,d,ids,roots,geo=physical(model)
    xyz=w[0,:,3]
    if m['intervals']!=6:
        np.testing.assert_allclose(np.linalg.norm(xyz[:,:2],axis=1)[xyz[:,2]>0],
            mesh.skin(xyz[xyz[:,2]>0,2]),rtol=1.e-13,atol=2.e-15)
        assert abs(xyz[-1,-1]-2.4384)<1.e-14
    return dict(**geo,intervals=w.shape[1],base_cells=r,span_cells=s,fixed_aft_cells=aft*96,
        physical_fin_panels=4*m['fin_panels_per_arm'],unknowns=int(abs(d).max()))

def inspect_grid(root,span,target,compact=False):
    """Build an independent station list, then check the full physical body."""
    from stream import make
    m=make(root,span,target,compact)
    meta=inspect(m)
    w=m[0]
    # Holding n at the root changes the number of physical samples on the
    # aft section compared with changing n on the complete vehicle.
    steps=lambda x: max(1,round(x*target/.1524))
    aft,_=mesh.profile(root,compact)
    aft=aft[aft[:,1]<=.254]
    z=aft[:,1]
    if not compact:
        z=np.r_[z,np.linspace(.254,1.8288,steps(1.5748)+1)[1:],
                 np.linspace(1.8288,2.4384,steps(.6096)+1)[1:]]
    np.testing.assert_allclose(w[:,:,3,2],np.broadcast_to(z[1:],w.shape[:2]),rtol=0.,atol=1.e-14)
    assert len(z)-1==meta['intervals']
    h=2*meta['intervals']-1
    K=int(abs(m[3]).max())
    meta.update(target_n=target,shell_block=h,arm_currents=K,
                scratch_bytes=(49*h*h+96*K*h)*16)
    return m,meta

def audit(z):
    """Check a complete streamed archive without generating new fields."""
    model,row=inspect_grid(int(z['root_count']),int(z['span']),int(z['target_n']),bool(z['compact']))
    for key,v in model[-1].items():
        np.testing.assert_allclose(z[key],v,atol=1.e-11,rtol=1.e-12)
    assert int(z['disk_bytes'])==row['scratch_bytes']
    assert np.isfinite(z['diag']).all() and z['diag'].shape==(53,2)
    assert z['diag'][:,1].max()<1.e-7 and max(z['symmetry'])<1.e-7
    assert np.isfinite(z['roots']).all() and z['roots'].shape==(4,row['trace_edges']//4,108)
    cols=np.unique(abs(model[3][-row['trace_edges']//4:]))
    np.testing.assert_array_equal(z['root_ids'],cols[cols>0]-1)
    r=z['ranks']
    np.testing.assert_array_equal(np.sort(r[:,0]),np.arange(96))
    assert (r[:,1]>0).all() and r[:,1].max()<=row['arm_currents']
    assert r[:,2].min()>=0 and r[:,2].max()<5.e-10
    np.testing.assert_array_equal(z['az'],np.arange(0,360,5))
    np.testing.assert_array_equal(z['el'],[-60,0,60])
    bare=z['bare_modes'].sum(0)
    sector=z['sector'].reshape(4,18,3,2)
    for j in range(4):
        np.testing.assert_allclose(sector[j],z['arm_terms'][j]+z['wall_terms'][(-j)%4::4].sum(0),
                                   atol=1.e-11,rtol=1.e-10)
    for name,data in [('bare',bare),('amp',bare+sector.sum(0))]:
        np.testing.assert_allclose(z[name],np.tile(data,(4,1,1)),atol=1.e-11,rtol=1.e-10)
    return row

if __name__=='__main__':
    for n in (32,40,48,56):
        print(inspect_grid(32,16,n)[1])
