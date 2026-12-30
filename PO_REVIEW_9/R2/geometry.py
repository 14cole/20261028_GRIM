"""Build the bands only, verifying seam, unchanged cover and shared edges before a solve."""
from run import HERE,ROOT,solve,prepare,long
import numpy as np
from mesh import check
import tempfile
from pathlib import Path
from unittest.mock import patch

def band(pieces,tag):
    g=solve.ds.geo
    original=g.exterior,g.seams
    prepare(pieces,tag)
    def observe(n,f,M,**kw):
        tri,ed,(hi,lo,*_),N=solve.ds.s.band('full',n,1,kw['flip'],False)
        _,x=g.junction(tri,ed)
        assert len(x)==168
        return dict(seams=[hi,lo],triangles=tri,fin=g._fins,xyz=x,rows=N)
    try:
        with tempfile.TemporaryDirectory() as tmp,patch.object(solve.fixed.compress,'run',observe):
            solve.fixed.HERE=Path(tmp)
            solve.fixed.solve(6,10,16,'std')
            with np.load(next(Path(tmp).glob('fields*.npz'))) as z:
                return dict(z)
    finally:
        g.exterior,g.seams=original

def save():
    samples={}
    with np.load(ROOT/'PO_REVIEW_8/R2/fields_6_10_16_high.npz') as z:base=z['root_xyz']
    for n in [1,2,3]:
        for tag in ['std','reverse']:
            obj=band(n,tag)
            np.testing.assert_array_equal(obj['xyz'],base)
            assert obj['rows']==10392+576*(n-1)
            assert obj['fin'].sum()==3456
            samples[f's{n}_{tag}']=obj['triangles']
    check(samples).to_csv(HERE/'geometry.csv',index=False)
    np.savez_compressed(HERE/'surfaces.npz',**samples)
if __name__=='__main__':save()
