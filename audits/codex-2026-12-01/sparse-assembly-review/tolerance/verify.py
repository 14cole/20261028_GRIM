"""Fast integrity and outcome checks directly on archived receipts and complex fields."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
res=root/'results'
def receipt(tag):return json.loads((res/(tag+'.json')).read_text())
def bank(tag):
    with np.load(res/(tag+'.npz')) as f:
        assert np.array_equal(f['angles'],np.arange(0.,360.,2.))
        a=np.vstack((f['TE'],f['TM']))
    assert a.shape==(2,180) and np.iscomplexobj(a) and np.isfinite(a).all()
    return a
def compare(a,b):
    return np.max(abs(a-b),axis=1)/np.max(abs(b),axis=1)
for rpath in sorted(res.glob('*-audit.host.json')):
    tag=rpath.name.removesuffix('-audit.host.json')
    plain,checked=(receipt(tag+x) for x in ('','-audit'))
    assert plain['published']==checked['published']
    if plain['published']:np.testing.assert_array_equal(bank(tag),bank(tag+'-audit'))
    for op in checked['operators']:
        for item,trace in zip(op['stats'],op['exhaustive'],strict=True):
            assert len(trace['lists'])==item['far']+item['dense_far']
            assert sum(m*w for m,w in (d['size'] for d in trace['lists']))==trace['entries']
for key in ('p1-b8','p1-b6'):
    r=receipt(key)
    assert not r['published'] and 'exact sample-row backward error' in r['error']
    assert len(r['operators'])==2 and r['operators'][1]['tolerance']==r['list_tol']/10
for key in ('p1-a10','p1-a8'):
    r=receipt(key)
    assert r['published'] and r['operators'][0]['rejection']
    assert r['metadata']['linear_backend']=='cpu_compressed'
assert receipt('auto-stock')['metadata']['mesh_convergence_certified']
assert not receipt('auto-stock')['operators']
np.testing.assert_array_equal(bank('auto-stock'),bank('auto-b8'))
assert np.max(compare(bank('p1-stock'),bank('p1-dense')))<1e-11
assert np.max(compare(bank('p1-b10'),bank('p1-dense')))<1e-8
rr=compare(bank('ref-grade7'),bank('volume-15'))
assert np.max(rr)<1e-4
print('Checked auditable far-list coverage, fallbacks/refusals, both polarizations, complete angle banks, and reference agreement',rr)
np.testing.assert_array_equal(bank('witness'),bank('p1-c11'))
with np.load(res/'witness-op0-pol0.npz') as f:
    err=f['all_raw'];sample=f['sample_rows'];worst=int(err.argmax())
    assert len(sample)==64 and worst not in set(sample) and f['original_row'][worst]==385
    assert err[worst]>1.9e-11 and max(err[sample])<1e-11
    assert np.count_nonzero(f['block3_raw']>1e-11)==1
    print('Counterexample confirmed at original TE row',int(f['original_row'][worst]))
