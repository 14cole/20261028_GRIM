"""Recompute all recorded field errors and equivalent-source identities from raw exports."""
from pathlib import Path
import json
import numpy as np
r=Path(__file__).resolve().parent

def frac(x,ref):
    assert x.shape==ref.shape==(180,) and np.isfinite(x).all()
    return float(np.max(abs(x-ref))/np.max(abs(ref)))
count=0
for file in sorted(r.glob('**/run.json')):
    d=json.loads(file.read_text());case=d['case']
    fields=file.parent/'fields.npz'
    if fields.exists():
        with np.load(fields) as z:
            assert np.array_equal(z['angles'],np.arange(0,360,2))
            f={p:z[p] for p in ('TE','TM')}
    else:
        with np.load(file.parent/'export.grim') as z:
            assert list(z['polarizations'])==['VV','HH']
            f={p:z['rcs_complex'][:,0,0,j] for j,p in enumerate(('TE','TM'))}
    if case=='transparent':
        assert max(np.max(abs(x)) for x in f.values())<1e-12
    else:
        with np.load(r/'refs'/(case+'_s128.npz')) as ref:
            for p,x in f.items():
                assert np.isclose(frac(x,ref[p]),d['error'][p],rtol=1e-10,atol=1e-14)
    count+=1
for case in ['asymmetric','near_gap']:
    with np.load(r/'projections'/(case+'-contrast')/'fields.npz') as native:
        for route in ['surface','surface-svd']:
            with np.load(r/'projections'/(case+'-'+route)/'fields.npz') as test:
                assert max(frac(test[p],native[p]) for p in ['TE','TM'])<2e-10
print(count,'field exports checked, including zero-contrast controls and both equivalent-surface controls')
