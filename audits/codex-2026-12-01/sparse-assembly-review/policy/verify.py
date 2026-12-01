"""Assert known research outcomes from the measured screens without running GHOST."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent/'results'
def load(f):return json.loads((root/f).read_text())
def cases(name):
    data=load(name+'.screen.json')
    truth={r['cluster'] for r in data['lists'] if max(r['truth'])>1}
    checks={}
    for width in ('8','32'):
        k=int(width)
        assert sum(row['m']*k for row in data['lists'])==data['charge'][width]
        for row in data['lists']:
            q=row['gates'][width]
            np.testing.assert_allclose(q['extrapolated'],np.asarray(q['partial'])*row['w']/k,rtol=3e-14,atol=1e-15)
            if 'fresh_truth' in row:
                assert (max(row['truth'])>1)==(max(row['fresh_truth'])>1)
        checks[k]=[{r['cluster'] for r in data['lists'] if max(r['gates'][width][kind])>1} for kind in ('partial','extrapolated')]
    return truth,checks
truth,checks=cases('mixed12_nested');assert truth=={7,114} and checks[8]==checks[32]==[set(),{114}]
truth,checks=cases('mixed12_shipping');assert truth==set() and checks[8]==checks[32]==[set(),set()]
truth,checks=cases('mixed24_nested');assert truth=={100,245} and checks[8]==[set(),{245}] and checks[32]==[set(),{100,225}]
truth,checks=cases('mixed24_shipping');assert truth==set() and checks[8]==checks[32]==[set(),set()]
for j in load('auto_screen.json'):
    assert j['bad']==j['partial']==[9]
    assert j['extrapolated']==([9,58] if j['width']==8 and j['unknowns']==5247 else [9])
for f in root.glob('*.blocks.npz'):
    info=load(f.name.replace('.blocks.npz','.screen.json'))
    rows={r['cluster']:r for r in info['lists']}
    with np.load(f) as bank:
        for name in bank.files:
            i,j=map(int,name.removeprefix('cluster').split('_pol'))
            array=bank[name];row=rows[i]
            np.testing.assert_allclose(row['fresh_truth'][j],array.sum(axis=1).max(),rtol=3e-14,atol=1e-14)
            for k in (8,32):
                cols=np.floor((np.arange(k)+.5)*row['w']/k).astype(int)
                # Rebuilding a skinny low-rank GEMM can introduce a small rounding difference.
                # The maximum tolerance is in units of the 1e-11 whole-row release threshold.
                np.testing.assert_allclose(row['gates'][str(k)]['partial'][j],array[:,cols].sum(axis=1).max(),rtol=1e-4,atol=1e-4)
for f in root.glob('*.compliant.npz'):
    info=load(f.name.replace('.compliant.npz','.screen.json'))
    rows={r['cluster']:r for r in info['lists']}
    with np.load(f) as bank:
        for name in [n.removesuffix('_sum') for n in bank if n.endswith('_sum')]:
            i,j=map(int,name.removeprefix('cluster').split('_pol'));row=rows[i]
            np.testing.assert_allclose(row['fresh_truth'][j],bank[name+'_sum'].max(),rtol=3e-14)
            np.testing.assert_allclose(row['fresh_truth'][j],bank[name+'_peakrow'].sum(),rtol=3e-14)
            for k in (8,32):
                np.testing.assert_allclose(row['gates'][str(k)]['partial'][j],bank[f'{name}_sample{k}'].sum(axis=1).max(),rtol=1e-4,atol=1e-4)
print('Archived row/column comparisons and held-out controller checks verified.')
