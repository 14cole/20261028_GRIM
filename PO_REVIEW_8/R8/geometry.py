"""Use the exact R2 belt and source path. Never allocate the dense system."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R2'))
import solve as r2
ds=r2.ds
fixed=r2.fixed

def dimensions(g):
    seams=ds.geo.seams  # fixed.solve replaces this inside the call
    skin=ds.geo.exterior
    original=fixed.compress.run
    row={}
    def capture(n,f,M,**kw):
        assert n==g and f==10 and M==40 and kw['refine']==16
        t,edges,(a,b,upper,center,width),N=ds.s.band('full',n,1,False,False)
        root,xyz=ds.geo.junction(t,edges)
        U=ds.s.transformation(t,edges,N)
        pos,_=ds.s.source(t,edges,N,ds.fw.q7)
        high=ds.long.profile(16)
        end_intervals=np.count_nonzero((high[:,1]<b-1e-9)|(high[:,1]>a+1e-9))
        assert end_intervals==733
        # Rebuild only the compression basis, omitting the large matrix tables.
        cap=ds.s.BorPecSolver(np.vstack([high[high[:,1]>a+1e-9][::-1],
                                        [float(ds.long.radius(a)),a]]).tolist(),10e9)
        grid=ds.s.gauss_on_generatrix(cap.gen,order=5)
        assert len(grid.z)==3500
        rows,_,rank,audit=fixed.compress.row_map(grid,pos,cap.k,40)
        assert len(rows)==203+rank and 0<rank<=112
        row.update(rank=rank,audit=audit,meridian_rows=len(rows)+165)
        # Same representative check as direct_sector.fundamental. In a tie move
        # just the indexing ray. This leaves the physical geometry unchanged.
        middle=(t[:,[1,2,0]]+t[:,[2,0,1]]).reshape(-1,3)/2
        representative=np.empty((N,3))
        representative[abs(edges.ravel())-1]=middle
        phi=np.arctan2(representative[:,1],representative[:,0])
        for ray in (33.,33.137,33.321):
            inside=((phi+np.deg2rad(ray))%(2*np.pi))<np.pi/2
            if np.array_equal(np.sort(U[0].indices[inside]),np.arange(N//4)):break
        else:raise ValueError('sector boundary tie')
        row.update(g=n,triangles=len(t),rows=N,sector=N//4,root=len(root),ends=len(center),
                   indexing_deg=ray,unique=pos.shape[1],shell_intervals=end_intervals,
                   band_mm=1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2).max(),
                   min_seam_mm=1000*b,max_seam_mm=1000*a)
        return {'seams':[a,b]}
    # fixed.solve ordinarily saves a field file. Supersede the writer here.
    from unittest.mock import patch
    try:
        with patch.object(fixed.compress,'run',capture),patch.object(fixed.np,'savez_compressed',lambda *a,**k:None):
            fixed.solve(g,10,16,'high')
    finally:
        fixed.compress.run=original
        ds.geo.seams=seams
        ds.geo.exterior=skin
    return row

if __name__=='__main__':
    rows=[]
    for g in range(5,20):
        rows.append(dimensions(g))
        print(rows[-1],flush=True)
    pd.DataFrame(rows).to_csv(HERE/'geometry.csv',index=False)
