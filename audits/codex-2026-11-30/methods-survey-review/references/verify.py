"""Verify archived references use their literal edge geometry, full angular grid, and expected number of panels."""
from pathlib import Path
import argparse
import json
import numpy as np
from ref import NOTCH, TWIN, ANGLES

def validate(root):
    rows={}
    for path in sorted(root.glob('*/fields.npz')):
        out=path.parent
        meta=json.loads((out/'record.json').read_text())
        expected=[NOTCH] if meta['case']=='notch' else TWIN
        polys=[]
        for line in (out/'input.geo').read_text().splitlines():
            words=line.split()
            if words and words[0]=='Segment:':
                polys.append([])
            if len(words)==4:
                polys[-1].append(np.asarray(words,float))
        assert len(polys)==len(expected)
        longest=0.
        for chain,truth in zip(polys,expected):
            x=np.array(chain)
            assert np.max(abs(x[:,2:]-np.roll(x[:,:2],-1,axis=0))) < 1e-15
            start=truth
            d=np.roll(truth,-1,axis=0)-truth
            lengths=np.linalg.norm(d,axis=1)
            for pt in x[:,:2]:
                t=np.clip(np.sum((pt-start)*d,axis=1)/lengths**2,0.,1.)
                longest=max(longest,np.min(np.linalg.norm(pt-start-d*t[:,None],axis=1)))
            assert abs(np.linalg.norm(x[:,2:]-x[:,:2],axis=1).sum()-sum(lengths))<1.e-13
        assert longest < 1e-13
        assert sum(len(p) for p in polys)==meta['panel_count']
        assert meta['quality_gate']['passed']
        assert meta['dense_largest_system']==meta['degree']*meta['panel_count']
        with np.load(path) as z:
            np.testing.assert_array_equal(z['angles'],ANGLES)
            assert z['TE'].shape==z['TM'].shape==(180,)
        rows[out.name]={'max_distance_from_original_edge_m':longest,'panels':meta['panel_count']}
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('results',nargs='?',type=Path,default=Path(__file__).resolve().parent/'results')
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    r=validate(a.results)
    if a.out: a.out.write_text(json.dumps(r,indent=2)+'\n')
    print('Verified',len(r),'reference field pairs.')
