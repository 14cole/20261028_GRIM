"""Put both splits on the same four triangles, conserving normal flux."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R2'))
import run
ds=run.solve.ds
long=ds.long
geo=ds.geo
old_band=ds.s.band

def surface(t,mask):
    # Find the boundary cycle of each consecutive pair independent of winding.
    g=t[mask].reshape(-1,2,3,3)
    same=(g[:,0,:,None]==g[:,1,None]).all(axis=-1)
    assert np.all(same.sum((1,2))==2)
    i=np.arange(len(g))
    b=same.any(2).argmin(1)
    d=same.any(1).argmin(1)
    A,B,C,D=g[i,0,(b-1)%3],g[i,0,b],g[i,0,(b+1)%3],g[i,1,d]
    assert np.all(g[i,1,(d+1)%3]==A) and np.all(g[i,1,(d-1)%3]==C)
    # Orthogonal nearest points A+u(C-A) and B+v(D-B).
    R=np.stack([C-A,B-D],2)
    H=R.transpose(0,2,1)
    u,v=np.linalg.solve(H@R,H@(B-A)[:,:,None])[:,:,0].T
    assert np.min([u,v,1-u,1-v])>0.1
    P=A+u[:,None]*(C-A)
    Q=B+v[:,None]*(D-B)
    assert np.max(abs(H@(P-Q)[:,:,None]))<1.e-17
    sides=np.stack([A,B,C,D],1)
    return sides,np.stack([P,Q]),np.stack([u,v])

def subdivide(sides,p):
    c=np.broadcast_to(p[:,None,:],sides.shape)
    x=np.stack([sides,np.roll(sides,-1,axis=1),c],axis=2)
    return x.reshape(-1,3,3)

def adapt(case,shape):
    if case=='B':
        geo.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        geo.TIP_MM=4/long.factor
    assert case in ['A','B']
    run.prepare(3,'wall')
    exterior=long.original_exterior
    def split(*args,**kw):
        t=exterior(*args,**kw)
        mask=geo._fins
        sides,both,ratios=surface(t,mask)
        xyz=subdivide(sides,both['TF'.index(shape)])
        out=np.ascontiguousarray(np.vstack([t[~mask],xyz]))
        geo._fins=np.arange(len(out))>=(~mask).sum()
        split.sides=sides*long.factor
        split.ratio=ratios
        split.points=both*long.factor
        split.mask=geo._fins
        return out
    long.original_exterior=split
    return split


def transfer():
    # Geometry only on B. Keep the seam and original vertex generator.
    split=adapt('B','T')
    def audit(n,f,M,**kw):
        t,ed,_,N=old_band('full',n,1,False,False)
        _,xyz=geo.junction(t,ed)
        for variant in ['wall','reverse']:
            saved=HERE.parents[1]/'PO_REVIEW_13/R8'/f'fields_6_10_16_B_{variant}.npz'
            np.testing.assert_array_equal(np.load(saved)['root_xyz'],xyz)
        np.savez_compressed(HERE/'B_geometry.npz',sides=split.sides,points=split.points,
                            ratio=split.ratio,root_xyz=xyz)
        raise SystemExit
    run.solve.fixed.compress.run=audit
    run.solve.run(6,16,'geometry')
if __name__=='__main__':transfer()
