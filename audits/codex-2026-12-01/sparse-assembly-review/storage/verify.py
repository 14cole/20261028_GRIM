"""Re-score measured complete solves and exhaustive row receipts with NumPy alone."""
from pathlib import Path
import json
import numpy as np
r=Path(__file__).resolve().parent/'results'
for case in ('mixed','foil'):
    banks={}
    for mode in ('stock','cross'):
        full=[f for f in r.glob('*-'+case+'-'+mode+'.npz') if 'error' not in f.name]
        assert full, (case,mode)
        for p in sorted(full):
            base=str(p)[:-4]; rec=json.loads(Path(base+'.json').read_text())
            receipt=json.loads(Path(base+'.timing.json').read_text())
            assert rec['ok'] and rec['meta']['linear_backend']=='cpu_hmatrix'
            assert rec['tolerance']==1e-12 and rec['gate']==1e-11
            assert receipt['status']==0 and receipt['wall']>0
            with np.load(p) as d:
                np.testing.assert_array_equal(d['angles'],np.arange(0.,360.,2.))
                fields=np.stack([d[p] for p in ('TE','TM')])
            if mode in banks:np.testing.assert_allclose(fields,banks[mode],atol=1e-13*np.max(abs(fields)),rtol=1e-13)
            banks[mode]=fields
    e=np.max(abs(banks['cross']-banks['stock']),axis=1)/np.max(abs(banks['stock']),axis=1)
    print(case,'field difference relative to own shipping fixed field',e)
    assert max(e)<1e-8
    checks=r/('audit-'+case+'-errors.npz')
    if checks.exists():
        with np.load(checks) as d: allrows=d['errors'].max(axis=2)
        rec=json.loads((r/('audit-'+case+'.json')).read_text())
        np.testing.assert_allclose(allrows,rec['assemblies'][0]['exhaustive']['aggregate'],rtol=1e-13,atol=0)
        print(case,'full physical and dimensionless cumulative error',allrows)
