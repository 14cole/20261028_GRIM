"""Refine only the two end strips. Preserve all other vertices and physical joins."""
import numpy as np
import pandas as pd

def split(t,fin,scale,pieces,reverse=False):
    assert pieces>=1
    g=t[~fin].reshape(-1,2,3,3)
    a,b,c,d=(g[:,0,0],g[:,0,1],g[:,1,1],g[:,1,2]) if reverse else (g[:,0,0],g[:,0,1],g[:,0,2],g[:,1,2])
    assert np.max(abs(a[:,2]-b[:,2]))<1e-12 and np.max(abs(c[:,2]-d[:,2]))<1e-12
    seam=np.isclose((c[:,2]-a[:,2])*scale,.0127,rtol=0,atol=1e-11)
    assert seam.sum()==192
    pairs=[]
    for i in range(len(g)):
        if not seam[i]:
            pairs.append(g[i])
            continue
        A,B,C,D=a[i],b[i],c[i],d[i]
        for j in range(pieces):
            l,r=j/pieces,(j+1)/pieces
            v,w=(1-l)*A+l*D,(1-l)*B+l*C
            x,y=(1-r)*B+r*C,(1-r)*A+r*D
            pairs.append([[v,w,y],[w,x,y]] if reverse else [[v,w,x],[v,x,y]])
    wall=np.array(pairs).reshape(-1,3,3)
    original=t[~fin]
    def stats(tri):
        areas=.5*np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        return np.r_[areas.sum(0),np.linalg.norm(areas,axis=1).sum(),np.linalg.det(tri).sum()/6]
    np.testing.assert_allclose(stats(wall),stats(original),atol=1e-13,rtol=1e-12)
    assert len(wall)==len(original)+384*(pieces-1)
    out=np.concatenate([wall,t[fin]])
    if pieces==1:np.testing.assert_array_equal(out,t)
    return out,np.arange(len(out))>=len(wall)

def rows(samples):
    out=[]
    for k,tr in samples.items():
        pieces=int(k[1])
        fin=np.arange(len(tr))>=len(tr)-3456
        z=tr[:,:,2]
        strips=(~fin)&((z.max(1)<.05080001)|(z.min(1)>.20319999))
        assert strips.sum()==384*pieces
        q=tr[strips].reshape(-1,6,3)
        np.testing.assert_allclose(np.ptp(q[:,:,2],axis=1),.0127/pieces,atol=1e-12)
        for label,mask in [('fins',fin),('inner',(~fin)&~strips),('strips',strips)]:
            t=tr[mask]
            p=t.reshape(-1,6,3)
            gap=np.linalg.svd(p-p.mean(1,keepdims=True),compute_uv=False)[:,-1].max()
            side=1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2)
            normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            area=.5*np.linalg.norm(normal,axis=1)
            assert area.min()>0
            if label!='fins':assert gap<2e-12
            out.append(dict(grid=k,region=label,triangles=len(t),area_m2=area.sum(),
               volume_m3=np.linalg.det(t).sum()/6,
               max_edge_mm=side.max(),median_longest_mm=np.median(side.max(1)),
               max_normal_residual_mm=1e3*gap))
    return pd.DataFrame(out)

def check(samples):
    stats=rows(samples)
    for label in ['inner','strips']:
        q=stats[stats.region==label]
        assert np.ptp(q.area_m2)<1e-12 and np.ptp(q.volume_m3)<1e-12
    for k,m in samples.items():
        p=int(k[1])
        assert len(m)==6864+384*(p-1)
        ref=samples['s1_reverse' if k.endswith('reverse') else 's1_std']
        np.testing.assert_array_equal(m[-3456:],ref[-3456:])
        z=m[:-3456,:,2]
        w=ref[:-3456,:,2]
        def inner(x):return (x.max(1)>.05080001)&(x.min(1)<.20319999)
        if not k.endswith('wall'):
            np.testing.assert_array_equal(m[:-3456][inner(z)],ref[:-3456][inner(w)])
        for end in [.0381,.2159]:
            def ring(t):
                pts=t[:-3456].reshape(-1,3)
                return np.unique(pts[abs(pts[:,2]-end)<1e-12],axis=0)
            q=ring(m)
            assert len(q)==96
            np.testing.assert_array_equal(q,ring(ref))
    return stats
