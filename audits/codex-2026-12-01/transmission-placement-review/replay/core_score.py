"""Re-evaluate the lossless coated rectangle against independent native Galerkin and conforming FEM."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
res=root/'guard_fields'
def data(offset,stem):
    name=res/(offset+'_'+stem+'.npz')
    with np.load(name) as z:
        np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
        val={p:z[p] for p in ('TE','TM')}
    assert all(f.shape==(180,) and np.isfinite(f).all() for f in val.values())
    return val
def diff(candidate,reference):
    return {p:float(np.max(abs(f-reference[p]))/np.max(abs(reference[p]))) for p,f in candidate.items()}
out={}
for offset in ('0','0.001'):
    ref=data(offset,'native_8_12')
    row={'native_coarse':diff(data(offset,'native_6_8'),ref),
         'volume':diff(data(offset,'volume'),ref),'levels':[]}
    previous=None
    for level in ('6_6','8_10','10_14'):
        stem='multi_'+level
        val=data(offset,stem);meta=json.loads((res/(offset+'_'+stem+'.json')).read_text())
        row['levels'].append(dict(level=level,n=meta['unknowns'],err=diff(val,ref),air_guard=meta['air_guard'],
             TE_condition=meta['TE_condition_1'],TM_condition=meta['TM_condition_1'],
             change=None if previous is None else diff(previous,val)))
        previous=val
    for tol in (.001,.0001):
        first=next((d for d in row['levels'][1:] if max(d['change'].values())<=tol/2),None)
        row[f'ladder_{tol}']={'decision':'publish' if first else 'refuse',
                            'selected':first['level'] if first else None,
                            'err':first['err'] if first else None}
    out[offset]=row
(root/'core_scores.json').write_text(json.dumps(out,indent=2)+'\n')
assert out['0']['levels'][0]['air_guard']>.01 and max(out['0']['native_coarse'].values())<1e-5
assert max(out['0']['volume'].values())<2e-5
print(json.dumps(out,indent=2))
