"""Reconstruct the exact root and tip coordinates and check the interpolated surfaces."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
NINE=HERE.parents[1]/'PO_REVIEW_9'
sys.path.insert(0,str(NINE/'R1'))
import mesh

def inspect():
    rows=[]
    old=None
    for span in (10,15,20):
        shell,j,arm,i,touch,meta=mesh.make(20,96,radial=span)
        assert meta['root_edges']==168 and meta['span_cells']==span
        assert meta['fin_panels_per_arm']==42*span+20 and meta['intervals']==330
        front=arm[:20*span].reshape(span,20,4,3)
        back=arm[20*span:40*span].reshape(span,20,4,3)
        aft=arm[40*span:41*span].reshape(span,1,4,3)
        fore=arm[41*span:42*span].reshape(span,1,4,3)
        fixed=arm[42*span:] # outer tip plus root-adjacent wall cells
        assert fixed.shape==(62,4,3)
        match=[shell,j,touch,fixed]
        for side in (front,back,aft,fore):
            p=side[:,:,[0,3],:]
            q=side[:,:,[1,2],:]
            np.testing.assert_array_equal(q[:-1],p[1:])
            match.extend((p[0],q[-1]))
            cells=np.concatenate([p,q[-1:]],axis=0)
            truth=p[0]+np.linspace(0,1,span+1)[:,None,None,None]*(q[-1]-p[0])
            np.testing.assert_allclose(cells,truth,rtol=0,atol=1.e-15)
        if old is not None:
            for a,b in zip(old,match):np.testing.assert_array_equal(a,b)
        old=match
        panels=arm[:42*span]
        radius=1000*np.linalg.norm(panels[:,0]-panels[:,1],axis=1)
        cross=1000*np.linalg.norm(panels[:,0]-panels[:,3],axis=1)
        rows.append(dict(**meta,span_max_mm=radius.max(),span_min_mm=radius.min(),other_max_mm=cross.max()))
    return pd.DataFrame(rows)
if __name__=='__main__':print(inspect().to_string(index=False))
