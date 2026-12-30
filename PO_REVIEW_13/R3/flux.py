"""Compare oriented fluxes using geometric bins, including the two end traces."""
import sys
import numpy as np
import pandas as pd
from chord import R12,model,mesh,stream
sys.path.insert(0,str(R12/'R2'))
import analyze as a

def same_surface(z):
    """Check all stations outside the root and linear subdivision inside it."""
    wall,_,arm,_,_,meta=z
    n=meta['n']
    lo=mesh.profile(32)[1]
    hi=lo+n
    np.testing.assert_allclose(wall[:,lo:hi,0,2],np.broadcast_to(
        np.linspace(.0508,.2032,n+1)[:-1],(96,n)),rtol=0,atol=2.e-15)
    # Consecutive chord strips are linear interpolants in the chord direction.
    # A shared first/last row therefore fixes every point of the bilinear surface.
    v=np.linspace(0.,1.,n+1)[None,:,None,None]
    def lines(x):
        q=x.reshape(-1,n,4,3)
        ends=np.stack([q[:,0][:,[0,1]],q[:,-1][:,[3,2]]],axis=1)
        y=ends[:,0:1]*(1-v)+ends[:,1:]*v
        np.testing.assert_allclose(q[:,:,[0,1]],y[:,:-1],rtol=0,atol=2.e-15)
        np.testing.assert_allclose(q[:,:,[3,2]],y[:,1:],rtol=0,atol=2.e-15)
        return ends
    f=meta['fin_panels_per_arm']
    assert f==33*n+32
    return [wall[:,:lo],wall[:,hi:],lines(wall[:,lo:hi]),lines(arm[:32*n]),
            arm[32*n:32*n+32],lines(arm[f-n:f])]

def mesh_check():
    old,new=model(32),model(40)
    for k,q in enumerate(stream.make(32,16,56)[:-1]):
        np.testing.assert_array_equal(q,old[k])
    for x,y in zip(same_surface(old),same_surface(new)):
        np.testing.assert_array_equal(x,y)
    return old,new

def dimensions(z,f,tag):
    """Recover physical connectivity and the actual wall-panel trace edge."""
    p,i,arm,ie,touch,meta=z
    n=meta['n']
    for k,v in meta.items():
        np.testing.assert_allclose(f[k],v,rtol=0,atol=1.e-13)
    _,_,ids,signs,g=a.geometry.physical(z)
    np.testing.assert_array_equal(ids,f['root_ids'])
    assert len(ids)==2*n+2 and signs.shape==(4,len(ids))
    assert int(f['drive_order'])==4 and not f['exact']
    np.testing.assert_array_equal(f['rule'],[2,4,6])
    np.testing.assert_array_equal(f['az'],a.AZ)
    np.testing.assert_array_equal(f['el'],a.EL)
    np.testing.assert_array_equal(np.sort(f['ranks'][:,0]),np.arange(96))
    assert f['diag'].shape==(53,2) and f['diag'][:,1].max()<1.e-7
    assert f['symmetry'].max()<1.e-7 and f['ranks'][:,2].max()<5.e-10
    h=2*meta['intervals']-1
    assert f['disk_bytes']==16*(49*h*h+96*h*int(abs(ie).max()))
    for j in range(4):
        np.testing.assert_allclose(f['sector'][j].reshape(18,3,2),
            f['arm_terms'][j]+f['wall_terms'][(-j)%4::4].sum(0),atol=1.e-11)
    np.testing.assert_allclose(a.tiles(f['bare_modes'].sum(0)),f['bare'],atol=1.e-11)
    # The appended wall traces follow the low-angle side, high-angle side,
    # aft end and forward end. Recover the root indices rather than assuming
    # that the numbering of unknowns follows this order.
    q=arm[-len(ids):]
    rows=ie[-len(ids):]
    row,edge=np.nonzero(rows)
    np.testing.assert_array_equal(row,np.arange(len(ids)))
    np.testing.assert_array_equal(edge,np.repeat([1,0,3,2],[n,n,1,1]))
    ix=rows[row,edge]
    assert (ix<0).all()
    pos=np.searchsorted(ids,abs(ix)-1)
    np.testing.assert_array_equal(ids[pos],abs(ix)-1)
    endpoints=q[row[:,None],np.array([[0,3],[1,2],[0,1],[3,2]])[edge]]
    length=np.linalg.norm(np.diff(endpoints,axis=1)[:,0],axis=1)
    assert (length>0.).all()
    for k in (0,n):
        ends=endpoints[k:k+n]
        np.testing.assert_allclose(ends[:-1,1],ends[1:,0],atol=1.e-15)
        np.testing.assert_allclose(ends[:,0,2],np.linspace(.0508,.2032,n+1)[:-1],atol=1.e-15)
        np.testing.assert_allclose(length[k:k+n],length[k],rtol=1.e-12)
    np.testing.assert_allclose(endpoints[[0,n],0],endpoints[-2],atol=1.e-14)
    np.testing.assert_allclose(endpoints[[n-1,2*n-1],1],endpoints[-1],atol=1.e-14)
    x=f['roots']
    assert x.shape==(4,len(ids),108)
    # Transform sectors back to physical arms and orient outward on wall.
    first=np.fft.ifft(x,axis=0)[:,pos]*np.sign(ix)[None,:,None]
    np.testing.assert_allclose(np.fft.fft(first,axis=0),-x[:,pos],rtol=1.e-12,atol=1.e-12)
    g.update(grid=tag,**meta)
    return g,first,length

def partition(x,length,bins):
    """Integrate piecewise constant normal traces over common intervals."""
    n=(len(length)-2)//2
    sides=x[:,:2*n].reshape(4,2,n,-1)
    ds=length[:2*n].reshape(2,n)
    if bins==8:
        y=sides.reshape(4,2,8,n//8,-1).sum(3)
        ell=ds.reshape(2,8,-1).sum(2)
    else:
        assert bins==160 and bins%n==0
        r=bins//n
        y=np.repeat(sides/r,r,axis=2)
        ell=np.repeat(ds/r,r,axis=1)
    np.testing.assert_allclose(y.sum(2),sides.sum(2),rtol=1.e-12,atol=1.e-12)
    return np.concatenate([y.reshape(4,2*bins,-1),x[:,-2:]],axis=1),np.r_[ell.ravel(),length[-2:]]

def metrics(old,new,fo,fn):
    stats=[]
    coarse=[]
    fine=[]
    for grid,model0,fields in [('F871',old,fo),('C879',new,fn)]:
        g,x,ds=dimensions(model0,fields,grid)
        stats.append(g)
        coarse.append(partition(x,ds,8))
        fine.append(partition(x,ds,160))
        np.testing.assert_allclose(fine[-1][0][:,:320].reshape(4,16,20,-1).sum(2),
                                   coarse[-1][0][:,:16],atol=1.e-12)
    def ratio(x,y,slice_=slice(None),weighted=False):
        (p,edge),(q,edge2)=x,y
        np.testing.assert_allclose(edge,edge2,rtol=1.e-12)
        if weighted:
            p=p/np.sqrt(edge)[None,:,None]
            q=q/np.sqrt(edge2)[None,:,None]
        norm=lambda t:np.linalg.norm(t[:,slice_],axis=(0,1))
        return np.tile(norm(q-p)/norm(p),4)
    result=dict(root_rel=ratio(*coarse),sides_rel=ratio(*coarse,slice(0,16)),
        ends_rel=ratio(*coarse,slice(16,None)),coarse_density_rel=ratio(*coarse,weighted=True),
        resolved_density_rel=ratio(*fine,weighted=True))
    # Resolve contributions by physical station. Combine arms before pooling
    # all unique azimuths, ensuring both sides share the same interval.
    rows=[]
    (c0,d0),(c1,d1)=coarse
    (f0,l0),(f1,l1)=fine
    def pool(x):
        return x.reshape(4,x.shape[1],18,3,2).sum(axis=(0,2))
    fine_energy=pool(abs((f1-f0)/np.sqrt(l0)[None,:,None])**2)
    def regroup(x):
        return np.concatenate([x[:320].reshape(2,8,20,3,2).sum((0,2)),x[320:]])
    energy=regroup(fine_energy)
    coarse_energy=pool(abs((c1-c0)/np.sqrt(d0)[None,:,None])**2)
    averaged=np.concatenate([coarse_energy[:16].reshape(2,8,3,2).sum(0),coarse_energy[-2:]])
    assert np.all(averaged<=energy*(1+1.e-10))
    since=np.array([.0508,.2032])
    cuts=np.linspace(*since,9)
    for j,el in enumerate(a.EL):
        for k,pol in enumerate(['VV','HH']):
            total=energy[:,j,k].sum()
            for r in range(10):
                if r<8:lo,hi=cuts[r:r+2]
                else:lo=hi=since[r-8]
                rows.append(dict(el_deg=el,pol=pol,part='sides' if r<8 else 'end',
                    lo_mm=1000*lo,hi_mm=1000*hi,
                    share=energy[r,j,k]/total,averaged_share=averaged[r,j,k]/total))
    table=pd.DataFrame(rows)
    np.testing.assert_allclose(table.groupby(['el_deg','pol']).share.sum().values,1.)
    return stats,c0,c1,result,table
