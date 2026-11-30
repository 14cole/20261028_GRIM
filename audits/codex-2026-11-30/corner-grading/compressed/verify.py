"""Verify that the stored collinear geometries represent a single physical polygon."""
from pathlib import Path
import json
import numpy as np

root=Path(__file__).resolve().parent
base=np.asarray(json.loads((root/'fixtures/spec.json').read_text())['vertices'])
edge=np.roll(base,-1,axis=0)-base
def area(z):
    w=np.roll(z,-1,axis=0)
    return .5*np.sum(z[:,0]*w[:,1]-w[:,0]*z[:,1])

cases=0
for file in sorted((root/'fixtures').glob('*.geo')):
    lines=file.read_text().splitlines()
    xy=np.array([list(map(float,z.split())) for z in lines[3:lines.index('IBCS_Resistances:')]])
    start,stop=xy[:,:2],xy[:,2:]
    assert np.array_equal(np.roll(start,-1,axis=0),stop)
    lengths=np.linalg.norm(stop-start,axis=1);assert lengths.min()>0
    mid=(start+stop)/2
    for pos in (start,mid,stop):
        offset=pos[:,None,:]-base[None,:,:]
        frac=np.einsum('nkd,kd->nk',offset,edge)/(edge**2).sum(1)
        projection=base+frac.clip(0,1)[:,:,None]*edge
        assert np.max(np.min(np.linalg.norm(pos[:,None,:]-projection,axis=2),axis=1))<1e-14
    assert abs(area(start)+area(base))<1e-14 and area(start)<0
    assert abs(lengths.sum()-np.linalg.norm(edge,axis=1).sum())<1e-14
    cases+=1
summary=json.loads((root/'summary.json').read_text())
assert summary['failures']=={}
for color,result in summary['runs'].items():
    assert result['largest_repeat_field_difference']<1e-12
assert max(v for p in summary['same_mesh_dense_vs_compressed'].values() for v in p.values())<1e-10
for shape,part in summary['tree_blocks'].items():
    row=summary['hierarchies'][shape]['TE']
    assert part['near']['entries']==row['near_coefficients'] and part['far']['entries']+part['near']['entries']==row['unknowns']**2
print('Verified',cases,'literal closed geometries and',len(summary['runs']),'run groups.')
