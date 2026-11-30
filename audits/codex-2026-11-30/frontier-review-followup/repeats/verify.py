"""Pull each publication from raw arrays, verify the gate/reuse comparisons and the claimed reference resolution."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent/'results'
pols=('TE','TM')
def load(stem):
    with np.load(root/(stem+'.npz')) as z:
        assert np.array_equal(z['angles'],np.arange(0,360,2))
        return {p:z[p] for p in z}
def delta(a,b,p):
    return float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p])))
records={}
for case in ['repeat20','distinct20']:
    name=case+'-'
    fine=load(name+'ref3-ref')
    for ref in ('ref2-ref','ref_p2-ref'):
        x=load(name+ref)
        assert max(delta(x,fine,p) for p in pols)<.0002
    cand=load(name+'maps-r1');g=load(name+'shipping-r1')
    er={t:{p:delta(x,fine,p) for p in pols} for t,x in [('maps',cand),('shipping',g)]}
    assert max(max(x.values()) for x in er.values())<.001
    for index in (1,2,3) if case=='repeat20' else (1,):
        for method,field in [('maps',cand),('shipping',g)]:
            x=load(name+method+'-r'+str(index))
            assert all(delta(x,field,p)<1.e-10 for p in pols)
    older={p:cand['level1_'+p] for p in pols}
    assert max(delta(older,cand,p) for p in pols)<=.0005
    exact_six=load(name+'maps6-r1')
    gate=json.loads((root/(name+'maps6-r1.json')).read_text())['levels'][-1]['six_limit_comparison']
    assert all(gate[p]['passed'] and delta(exact_six,cand,p)<1.e-10 for p in pols)
    r=json.loads((root/(name+'shipping-r1.json')).read_text())
    assert r['published'] and r['policy']['complex_max_limit']==.001
    assert r['levels'][-1]['mesh_convergence_certified']
    assert set(r['native_loaded']) >= {'libghost_table.so','libghost_far.so'}
    if case=='repeat20':
        rebuilt=load(name+'maps_no_reuse-supplemental')
        assert all(np.array_equal(cand[p],rebuilt[p]) for p in pols)
    records[case]=er
print(json.dumps(records,indent=2))
