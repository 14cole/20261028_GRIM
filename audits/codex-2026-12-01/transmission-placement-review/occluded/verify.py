"""Independent, solver-free checks of the geometric and publication counterexamples."""
from pathlib import Path
import json
import numpy as np
res=Path(__file__).resolve().parent/'results'
def err(a,b):return max(abs(a-b))/max(abs(b))
def read(stem,key='TE'):
    with np.load(res/(stem+'.npz'),allow_pickle=False) as a:
        assert np.array_equal(a['angles'],np.arange(180)*2.)
        v=a[key];assert v.shape==(180,) and np.isfinite(v).all()
        return v
def rec(stem):return json.loads((res/(stem+'.json')).read_text())
for case,blocked in [('blocked',True),('open',False)]:
    reference=read(case+'-fem-36-13')
    other=read(case+'-ghost-exact-8-11')
    assert err(reference,other)<1.1e-6
    first=read(case+'-native-20','coarse_TE');second=read(case+'-native-20','fine_TE')
    actual=read(case+'-native-20','published_TE')
    assert rec(case+'-native-20')['accepted'] and rec(case+'-native-20')['quality']['passed']
    assert np.array_equal(actual,read(case+'-strict-none-2-6'))
    assert err(first,second)<.001
    assert (err(actual,reference)>.001)==blocked and (err(actual,other)>.001)==blocked
    exact=rec(case+'-mesh-exact-2-6')
    filtered=rec(case+'-mesh-visible-2-6')
    if blocked:
        assert exact['panels_planned']==321 and filtered['panels_planned']==280
        assert rec(case+'-mesh-single-2-6')['panels_planned']==314
        hits=exact['target']['hits'];assert len(hits)==2
        np.testing.assert_allclose([h['xy'][1] for h in hits],[.0018585714285714286,.000754],atol=1e-13,rtol=0.)
        assert sum(bool(x['hits']) for x in exact['trace'])==6
        assert err(read(case+'-ghost-single-3-5'),read(case+'-ghost-exact-3-5'))<1e-11
    else:
        assert exact['panels_planned']==filtered['panels_planned']==140
        assert np.array_equal(read(case+'-multi-visible-6-6'),read(case+'-multi-exact-6-6'))
    assert (rec(case+'-guard-exact-6-6')['sigma']<.01)==blocked
    assert err(read(case+'-multi-exact-8-10'),reference)<3e-6
print('Verified actual ray crossings, the new native false publication, converged references, guard decisions and fine collocation fields.')
