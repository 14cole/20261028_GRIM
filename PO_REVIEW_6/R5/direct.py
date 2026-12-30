"""Two closed-surface equations on the connected exterior. Run one job per process."""
from pathlib import Path
import sys
import time
import resource
from unittest.mock import patch
import numpy as np
from scipy.spatial import cKDTree
import vehicle as g
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import combined as c


def rotation(t,parts):
    """Number signed edge orbits around z, after checking entire connectivity."""
    v,index=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
    tri=index.reshape(-1,3)
    a=2*np.pi/parts
    co,si=np.cos(a),np.sin(a)
    dist,nxt=cKDTree(v).query(v@np.array([[co,si,0],[-si,co,0],[0,0,1]]))
    if max(dist)>4.e-11 or len(np.unique(nxt))!=len(v):return None
    if set(map(tuple,np.sort(tri,axis=1)))!=set(map(tuple,np.sort(nxt[tri],axis=1))):return None
    edges=np.unique(np.sort(np.stack([tri,np.roll(tri,1,1)],2).reshape(-1,2),axis=1),axis=0)
    numbers={tuple(k):j for j,k in enumerate(edges)}
    other=np.array([numbers[tuple(k)] for k in np.sort(nxt[edges],axis=1)])
    signs=np.sign(np.diff(nxt[edges],axis=1).ravel())
    count=len(edges)//parts
    assert count*parts==len(edges)
    middle=v[edges].mean(1)
    order=np.argsort(np.arctan2(middle[:,1],middle[:,0])%(2*np.pi))
    perm=np.zeros(len(edges),np.int32)
    used=0
    for i in order:
        if perm[i]:continue
        used+=1
        j,s=i,1
        for p in range(parts):
            assert not perm[j]
            perm[j]=s*(used+p*count)
            j,s=other[j],s*signs[j]
        assert j==i and s==1
    assert used==count
    idx=np.argsort(abs(perm)).reshape(parts,count)
    return perm,idx,np.sign(perm[idx])


def calculate(key,n,f,flip,dense,fine):
    wall,cpu=time.perf_counter(),time.process_time()
    tri=g.exterior(key,n,flip)
    t,ed,ne=c.mesh(tri)
    nv=len(np.unique(t.reshape(-1,3).round(11),axis=0))
    area2=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
    volume=np.linalg.det(t).sum()/6
    assert nv-ne+len(t)==2 and min(area2)>0 and volume>0
    # An interface edge has exactly one incident triangle exterior to the
    # cylinder and a second on its skin. Each triangle points out of the solid.
    hit,xyz=g.junction(t,ed)
    hit=np.asarray(hit)
    xyz=np.asarray(xyz)
    assert len(hit)>0 and len(set(abs(hit)))==len(hit)
    assert xyz.shape==(len(hit),2,3)
    fins=g._fins
    assert len(hit)==len(g.CASES[key][1])*g.perimeter(n)
    direct=np.bincount(abs(ed[fins].ravel())-1,weights=np.sign(ed[fins].ravel()),minlength=ne)
    np.testing.assert_array_equal(np.sort(abs(hit)),np.flatnonzero(direct)+1)
    np.testing.assert_array_equal(direct[abs(hit)-1],np.sign(hit))
    N=g.CASES[key][0]
    orbit=rotation(t,N) if N>1 and not dense else None
    if orbit is None:
        N=1
        idx,sg=np.arange(ne)[None,:],np.ones((1,ne),np.int8)
    else:
        _,idx,sg=orbit
    print('case',key,n,f,'triangles',len(t),'RWG',ne,'sectors',N,'root',len(hit),flush=True)
    # Observe both reconstructed currents at the inverse transform. The
    # original transform is evaluated once and returned without alteration.
    inverse=np.fft.ifft
    flux=[]
    rows,cols=np.unravel_index(np.argsort(idx.ravel())[abs(hit)-1],idx.shape)
    assert np.array_equal(idx[rows,cols],abs(hit)-1)
    k=2*np.pi*f/.299792458
    def observe(*args,**kwargs):
        cur=inverse(*args,**kwargs)
        assert cur.shape==(N,ne//N,2,len(g.AZ)*len(g.EL))
        j=cur[rows,cols]*(sg[rows,cols]*np.sign(hit))[:,None,None]
        flux.append((1j*k*j.transpose(0,2,1)).reshape(len(hit),len(g.AZ),len(g.EL),2))
        return cur
    with patch.object(c,'order',lambda t,N:orbit),patch.object(c.np.fft,'ifft',observe):
        fields,cost=c.system(t,f,N=N,az=g.AZ,el=g.EL,weights=(1.,.5),quality=fine,cond=True)
    assert np.isfinite(fields).all() and cost[:,4].min()>0
    assert len(flux)==2 and np.isfinite(flux).all()
    edges=1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2)
    assert dense or N==g.CASES[key][0]
    return dict(amp=fields[...,:2],cross=fields[...,2:],root=np.stack(flux),root_xyz=xyz,
          az=g.AZ,el=g.EL,GHz=f,n=n,flipped=flip,quality=int(fine),sectors=N,
          triangles=len(t),unknowns=ne,edge_min_mm=edges.min(),edge_med_mm=np.median(edges),
          edge_max_mm=edges.max(),area_m2=area2.sum()/2,volume_m3=volume,diag=cost,
          cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-wall,
          peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)


if __name__=='__main__':
    key,n,f,*extra=sys.argv[2].split('/')
    out=calculate(key,int(n),int(f),'flip' in extra,'dense' in extra,'fine' in extra)
    print('seconds, MiB',out['wall_s'],out['peak_MiB'],flush=True)
    np.savez_compressed(HERE/('ref_'+sys.argv[2].replace('/','_')+'.npz'),**out)
